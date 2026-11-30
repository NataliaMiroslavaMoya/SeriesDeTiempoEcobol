

"""
Servidor principal de EcoBol.
Integra:
- Dashboard de series temporales.
- Detección de anomalías.
- Análisis de sentimientos.
- Predicciones.
- Mapa geográfico.
- Chatbot original.
- Bitácora.
"""

import os
import sys
import subprocess
from pathlib import Path

from flask import (
    Flask,
    jsonify,
    request,
    send_from_directory,
    abort
)
from flask_cors import CORS


# =====================================================
# 1. RUTAS PRINCIPALES
# =====================================================

BACKEND_DIR = Path(__file__).resolve().parent
ROOT = BACKEND_DIR.parent
FRONTEND_DIR = ROOT / "frontend"
PAGINAS_DIR = FRONTEND_DIR / "paginas"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


# =====================================================
# 2. IMPORTAR MODULOS
# =====================================================

import chatbot
from analitica.api import analitica_bp


# =====================================================
# 3. CONFIGURAR FLASK
# =====================================================

app = Flask(
    __name__,
    static_folder=str(FRONTEND_DIR),
    static_url_path=""
)

CORS(app)

app.register_blueprint(analitica_bp)


# =====================================================
# 4. DASHBOARD PRINCIPAL
# =====================================================

@app.route("/")
@app.route("/analitica")
def dashboard():

    return send_from_directory(
        str(FRONTEND_DIR),
        "analitica.html"
    )


# =====================================================
# 5. PAGINA PRINCIPAL ANTERIOR
# =====================================================

@app.route("/inicio")
def inicio():

    return send_from_directory(
        str(FRONTEND_DIR),
        "principal.html"
    )


# =====================================================
# 6. PAGINAS INDIVIDUALES DE ANALITICA
# =====================================================

@app.route("/analitica/series")
def pagina_series():

    return send_from_directory(
        str(PAGINAS_DIR),
        "series.html"
    )


@app.route("/analitica/predicciones")
def pagina_predicciones():

    return send_from_directory(
        str(PAGINAS_DIR),
        "predicciones.html"
    )


@app.route("/analitica/anomalias")
def pagina_anomalias():

    return send_from_directory(
        str(PAGINAS_DIR),
        "anomalias.html"
    )


@app.route("/analitica/sentimientos")
def pagina_sentimientos():

    return send_from_directory(
        str(PAGINAS_DIR),
        "sentimientos.html"
    )


@app.route("/analitica/mapa")
def pagina_mapa():

    return send_from_directory(
        str(PAGINAS_DIR),
        "mapa.html"
    )


@app.route("/analitica/bitacora")
def pagina_bitacora():

    return send_from_directory(
        str(PAGINAS_DIR),
        "bitacora.html"
    )


# =====================================================
# 7. ARCHIVOS CSS Y JAVASCRIPT DE LAS NUEVAS PAGINAS
# =====================================================

@app.route("/eco-assets/<path:archivo>")
def ecobol_assets(archivo):

    if archivo.startswith("css/"):
        carpeta = FRONTEND_DIR / "css"
        nombre = archivo[4:]

    elif archivo.startswith("js/"):
        carpeta = FRONTEND_DIR / "js"
        nombre = archivo[3:]

    else:
        abort(404)

    return send_from_directory(
        str(carpeta),
        nombre
    )


# =====================================================
# 8. CHATBOT ORIGINAL
# =====================================================

# =====================================================
# 8. CHATBOT ORIGINAL
# =====================================================

CHATBOT_DIR = FRONTEND_DIR / "chatbot"


@app.route("/chatbot/")
@app.route("/chatbot")
def pagina_chatbot():

    return send_from_directory(
        str(CHATBOT_DIR),
        "index.html"
    )


@app.route("/chatbot/<path:archivo>")
def archivos_chatbot(archivo):

    return send_from_directory(
        str(CHATBOT_DIR),
        archivo
    )

# =====================================================
# 9. ESTADO DEL SERVIDOR
# =====================================================

@app.route("/api/salud", methods=["GET"])
def salud():

    return jsonify({
        "estado": "correcto",
        "proyecto": "EcoBol",
        "mensaje": "Servidor funcionando correctamente."
    })


# =====================================================
# 10. OPCIONES DEL CHATBOT
# =====================================================

@app.route("/api/opciones", methods=["GET"])
def obtener_opciones():

    try:
        return jsonify(chatbot.opciones())

    except Exception as error:
        return jsonify({
            "error": str(error)
        }), 500


# =====================================================
# 11. CONSULTAS DEL CHATBOT
# =====================================================

@app.route("/api/chat", methods=["POST"])
def chat():

    try:
        datos = request.get_json(silent=True) or {}

        mensaje = str(datos.get("mensaje", ""))[:300]
        categoria = datos.get("categoria", "")
        departamento = datos.get("departamento", "")
        subtipo = datos.get("subtipo", "")
        enlaces = datos.get("enlaces", False)

        respuesta = chatbot.responder(
            mensaje,
            categoria,
            departamento,
            subtipo,
            enlaces
        )

        return jsonify(respuesta)

    except Exception as error:
        return jsonify({
            "error": "No se pudo procesar la consulta.",
            "detalle": str(error)
        }), 500


# =====================================================
# 12. ACTUALIZAR INFORMACION DEL CHATBOT
# =====================================================

@app.route("/api/actualizar", methods=["POST"])
def actualizar():

    token = os.environ.get("ADMIN_TOKEN")

    if not token or request.headers.get("X-Token") != token:
        return jsonify({
            "ok": False,
            "error": "No autorizado."
        }), 403

    script = ROOT / "scraping" / "scraping.R"

    if not script.exists():
        return jsonify({
            "ok": False,
            "error": "No se encontró scraping/scraping.R"
        }), 404

    try:
        proceso = subprocess.run(
            ["Rscript", str(script)],
            capture_output=True,
            text=True,
            timeout=600,
            check=False
        )

        correcto = proceso.returncode == 0

        return jsonify({
            "ok": correcto,
            "log": (proceso.stdout + proceso.stderr)[-3000:]
        }), 200 if correcto else 500

    except FileNotFoundError:
        return jsonify({
            "ok": False,
            "error": "No se encontró Rscript."
        }), 500

    except subprocess.TimeoutExpired:
        return jsonify({
            "ok": False,
            "error": "El proceso superó el tiempo máximo."
        }), 504


# =====================================================
# 13. INICIAR SERVIDOR
# =====================================================

if __name__ == "__main__":

    puerto = int(os.environ.get("PORT", 5000))

    app.run(
        host="127.0.0.1",
        port=puerto,
        debug=True
    )
