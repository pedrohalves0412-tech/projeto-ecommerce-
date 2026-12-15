
from flask import Flask, jsonify, request, g
from prometheus_flask_exporter import PrometheusMetrics
from prometheus_client import Gauge
import psutil
import logging
import json
import uuid
import time
from datetime import datetime, timezone

app = Flask(__name__)

# Configuracao do Prometheus
metrics = PrometheusMetrics(app)

cpu_usage = Gauge("system_cpu_usage", "Uso da CPU em porcentagem")
memory_usage = Gauge("system_memory_usage", "Uso da memoria em porcentagem")

cpu_usage.set_function(lambda: psutil.cpu_percent())
memory_usage.set_function(lambda: psutil.virtual_memory().percent)

# Configuracao dos logs
logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("loja-facil")

produtos = [
    {"id": 1, "nome": "Notebook", "preco": 2500.00},
    {"id": 2, "nome": "Celular", "preco": 1500.00},
    {"id": 3, "nome": "Fone de ouvido", "preco": 120.00}
]

@app.before_request
def iniciar_requisicao():
    g.inicio = time.perf_counter()
    g.trace_id = str(uuid.uuid4())

@app.after_request
def registrar_log(response):
    duracao = time.perf_counter() - g.inicio

    # Registra apenas dados operacionais, sem informacoes sensiveis.
    log = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": "ERROR" if response.status_code >= 500 else "INFO",
        "action": request.endpoint,
        "method": request.method,
        "status": response.status_code,
        "response_time_ms": round(duracao * 1000, 2),
        "trace_id": g.trace_id,
        "message": "Requisicao processada"
    }

    logger.log(
        logging.ERROR if response.status_code >= 500 else logging.INFO,
        json.dumps(log)
    )

    response.headers["X-Trace-ID"] = g.trace_id
    return response

@app.route("/")
def inicio():
    return "Bem-vindo à Loja Fácil!"

@app.route("/produtos")
def listar_produtos():
    return jsonify(produtos)

@app.route("/produtos/<int:id>")
def buscar_produto(id):
    produto = next((p for p in produtos if p["id"] == id), None)

    if produto:
        return jsonify(produto)

    return jsonify({"erro": "Produto não encontrado"}), 404

if __name__ == "__main__":
   app.run(debug=False)
