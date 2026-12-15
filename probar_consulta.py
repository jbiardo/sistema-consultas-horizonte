"""
Prueba UNA consulta contra el workflow de n8n (Tarea 3: "prueben una consulta antes de
conectar todo el inbox").

Manda la pregunta al Webhook como un bloque de UNA consulta, muestra la respuesta y la revisa
con las mismas reglas del contrato que usa processor.py. No lee el inbox ni modifica data/state.json.

Uso:
    python probar_consulta.py "¿Cómo puedo contactar al área administrativa?"
    python probar_consulta.py --prueba "¿Cuánto dura el curso?"

--prueba usa la URL de PRUEBA de n8n (/webhook-test/...). Sirve mientras el workflow todavía
no está publicado: antes hay que tocar "Execute workflow" en el editor de n8n, que queda
esperando UN pedido. Sin --prueba se usa la URL de producción de config.json.
"""

import json
import sys
from pathlib import Path

from http_client import WebhookError, call_n8n
from processor import armar_pedido, categorias_validas, datos_sin_respaldo, validar_respuesta
from tablero import leer_secciones

ID_PRUEBA = "consulta_prueba"
URL_POR_DEFECTO = "http://127.0.0.1:5678/webhook/consultas-bloques"
CARPETA = Path(__file__).resolve().parent   # carpeta del proyecto: funciona desde cualquier lugar


def leer_config():
    """Lee config.json (o config.example.json si todavía no existe)."""
    for nombre in ("config.json", "config.example.json"):
        ruta = CARPETA / nombre
        if ruta.exists():
            with open(ruta, encoding="utf-8") as archivo:
                return json.load(archivo)
    return {}


def main():
    if hasattr(sys.stdout, "reconfigure"):   # igual que en processor.py: un carácter raro no corta la salida
        sys.stdout.reconfigure(errors="replace")
    argumentos = sys.argv[1:]
    usar_prueba = "--prueba" in argumentos
    textos = [a for a in argumentos if a != "--prueba"]
    if not textos:
        sys.exit('Uso: python probar_consulta.py [--prueba] "texto de la consulta"')
    pregunta = " ".join(textos).strip()
    if not pregunta:
        # Igual que processor.py: una consulta vacía no se envía a n8n.
        sys.exit("La consulta está vacía: no se envió a n8n.")

    config = leer_config()
    config.setdefault("knowledge_file", "knowledge/knowledge_base.md")
    url = config.get("webhook_url", URL_POR_DEFECTO)
    secciones = leer_secciones(CARPETA / config["knowledge_file"])
    fuentes = sorted(secciones)
    categorias = categorias_validas(config, fuentes)
    if usar_prueba:
        url = url.replace("/webhook/", "/webhook-test/")

    print(f"URL: {url}")
    print(f"Consulta: {pregunta}\n")
    try:
        respuesta = call_n8n(url, armar_pedido([(ID_PRUEBA, pregunta)], config, categorias, fuentes))
    except WebhookError as exc:
        print(f"FALLA de conexión o de n8n: {exc}")
        if "404" in str(exc):
            print("Sugerencia: sin --prueba, el workflow tiene que estar publicado; "
                  "con --prueba, antes hay que tocar 'Execute workflow' en n8n.")
        sys.exit(1)

    resultados = respuesta.get("resultados") or [{}]
    respuesta = resultados[0]
    if "fallo" in respuesta:
        print(f"FALLA en n8n: {respuesta['fallo']}")
        sys.exit(1)
    print(json.dumps(respuesta, ensure_ascii=False, indent=2))
    problemas = validar_respuesta(respuesta, ID_PRUEBA, categorias, fuentes)
    if problemas:
        print("\nNO cumple el contrato:")
        for problema in problemas:
            print(f"  - {problema}")
        sys.exit(1)
    print("\nCumple el contrato.")
    # Calidad del contenido (Tarea 5): ¿los datos de la respuesta están en las fuentes citadas?
    sin_respaldo = datos_sin_respaldo(respuesta, secciones)
    if sin_respaldo:
        print("AVISO: revisar el contenido, no aparecen en las fuentes citadas: " + ", ".join(sin_respaldo))


if __name__ == "__main__":
    main()
