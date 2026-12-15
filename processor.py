"""
Procesador de consultas (versión 2: por bloques y genérico).

Responsabilidades de Python (ver docs/diseno.md):
  1. Leer cada consulta de la carpeta de entrada (inbox/): el nombre del archivo sin .txt es su id.
  2. Enviarlas a n8n en BLOQUES (por defecto de a 6) con call_n8n(): un pedido por bloque.
     En n8n un bucle las procesa de a una con Gemini y, si Gemini falla, reintenta solo.
  3. Comprobar que cada respuesta cumpla el contrato de la especificación técnica.
  4. Guardar los resultados en un diccionario por identificador (data/state.json).
  5. No reenviar consultas terminadas (resolved / needs_review) y reintentar las que dieron error
     en la próxima ejecución (un solo intento por ejecución: no hay ciclos infinitos).
  6. Registrar como "error" (lo decide Python, no el modelo): la consulta vacía o ilegible (sin
     enviarla), el fallo de conexión, el fallo que avisa n8n y la respuesta que no cumple el contrato.
  7. Avisar (sin cambiar el estado) cuando un número, hora o correo de una respuesta resolved no
     aparece en las secciones citadas: el control de fundamentación.
  8. Medir cuánto tarda cada bloque y la corrida completa, y agregarlo a data/tiempos.csv.

Es genérico: no hay nada de una institución escrito en el código. Las fuentes válidas se leen de
la base de conocimiento y las categorías salen de la configuración (si no se indican, se usan las
secciones de la base). Para usar la base de otra institución alcanza con ponerla en knowledge/ y
cambiar knowledge_file en la configuración.

Uso:
    python processor.py                       (usa config.json)
    python processor.py otra_config.json      (por ejemplo, para otra base o para comparar corridas)

Solo usa la biblioteca estándar de Python y la función call_n8n del starter.
"""

import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from http_client import WebhookError, call_n8n
from tablero import generar_tablero, leer_secciones

ESTADOS_FINALES = {"resolved", "needs_review"}      # estos no se vuelven a enviar
CAMPOS_CONTRATO = {"id", "category", "status", "answer", "reason", "sources"}


class EstadoCorruptoError(Exception):
    """El archivo de estado existe pero no se puede leer como un diccionario JSON."""


# --- Configuración ----------------------------------------------------------
CLAVES_CONFIG = ["webhook_url", "inbox_dir", "state_file"]


def cargar_config(ruta_config):
    """Lee config.json. Si falta, está mal escrito o le falta una clave, termina con un mensaje claro."""
    ruta = Path(ruta_config)
    if not ruta.exists():
        sys.exit(f"No existe {ruta}. Copien config.example.json como config.json y revísenlo.")
    try:
        with open(ruta, encoding="utf-8") as archivo:
            config = json.load(archivo)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        sys.exit(f"{ruta} no es un JSON válido: {exc}")
    if not isinstance(config, dict):
        sys.exit(f"{ruta} debe contener un objeto JSON con la configuración")
    faltan = [clave for clave in CLAVES_CONFIG if not config.get(clave)]
    if faltan:
        sys.exit(f"A {ruta} le faltan estas claves: {', '.join(faltan)} (ver config.example.json)")
    config.setdefault("knowledge_file", "knowledge/knowledge_base.md")
    config.setdefault("block_size", 6)      # consultas por pedido a n8n
    config.setdefault("pause_seconds", 0)   # pausa entre BLOQUES (ya no entre consultas)
    if not isinstance(config["block_size"], int) or config["block_size"] < 1:
        sys.exit(f"En {ruta}, block_size tiene que ser un número entero mayor que 0")
    return config


def datos_de_la_base(config):
    """Lee la base de conocimiento y devuelve (ruta, secciones, fuentes, categorías).
    Las fuentes válidas salen de la base; las categorías, de la configuración
    (si no están, se usan las mismas secciones de la base). fuera_de_alcance existe siempre."""
    ruta_base = Path(config["knowledge_file"])
    if not ruta_base.is_file():
        sys.exit(f"No existe la base de conocimiento {ruta_base} (revisar knowledge_file en la configuración).")
    if ruta_base.parent.name != "knowledge":
        sys.exit("La base tiene que estar en la carpeta knowledge/: es la única carpeta que ve n8n.")
    secciones = leer_secciones(ruta_base)
    fuentes = sorted(secciones)
    return ruta_base, secciones, fuentes, categorias_validas(config, fuentes)


def categorias_validas(config, fuentes):
    """Las categorías de la configuración o, si no hay, las fuentes de la base.
    Siempre se agrega fuera_de_alcance (para lo que no tiene que ver con la institución)."""
    categorias = list(config.get("categories") or fuentes)
    if "fuera_de_alcance" not in categorias:
        categorias.append("fuera_de_alcance")
    return categorias


# --- Estado (memoria entre ejecuciones) -------------------------------------
def cargar_estado(ruta_estado):
    """Devuelve el diccionario {id: resultado}. Si el archivo está dañado,
    lanza EstadoCorruptoError y NO lo toca, para no perder resultados anteriores."""
    ruta = Path(ruta_estado)
    if not ruta.exists():
        return {}
    try:
        with open(ruta, encoding="utf-8") as archivo:
            estado = json.load(archivo)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise EstadoCorruptoError(f"{ruta} no contiene JSON válido: {exc}") from exc
    if not isinstance(estado, dict):
        raise EstadoCorruptoError(f"{ruta} debe contener un objeto JSON (diccionario por identificador)")
    for id_consulta, registro in estado.items():
        if not isinstance(registro, dict):
            raise EstadoCorruptoError(f"{ruta}: el registro de {id_consulta!r} no es un objeto JSON")
    return estado


def guardar_estado(estado, ruta_estado):
    """Escribe primero un archivo temporal y después lo renombra:
    si el programa se corta justo al guardar, el estado anterior queda entero."""
    ruta = Path(ruta_estado)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(ruta.name + ".tmp")
    with open(temporal, "w", encoding="utf-8") as archivo:
        json.dump(estado, archivo, ensure_ascii=False, indent=2)
    os.replace(temporal, ruta)


# --- Consultas ---------------------------------------------------------------
def leer_consulta(ruta):
    """Lee el texto de la consulta.
    - 'utf-8-sig' acepta UTF-8 con o sin la marca BOM que agregan algunos editores.
    - Windows PowerShell 5.1 guarda en UTF-16 los archivos creados con '>': también se aceptan.
    Si el archivo no está en ninguna de las dos, decode() lanza UnicodeDecodeError y main()
    lo registra como error sin enviarlo."""
    datos = Path(ruta).read_bytes()
    if datos.startswith(b"\xff\xfe") or datos.startswith(b"\xfe\xff"):   # marca de UTF-16
        return datos.decode("utf-16").strip()
    return datos.decode("utf-8-sig").strip()


def validar_respuesta(respuesta, id_consulta, categorias, fuentes):
    """Revisa una respuesta contra el contrato. Devuelve una lista de problemas
    (lista vacía = respuesta correcta). Primero los campos, después los tipos,
    después los valores permitidos y al final la coherencia entre campos.
    Las categorías y las fuentes válidas no están fijas: llegan como parámetros."""
    if not isinstance(respuesta, dict):
        return ["la respuesta no es un objeto JSON"]

    # 1) Campos obligatorios: exactamente los seis del contrato
    problemas = []
    faltan = CAMPOS_CONTRATO - set(respuesta)
    sobran = set(respuesta) - CAMPOS_CONTRATO
    if faltan:
        problemas.append(f"faltan campos: {sorted(faltan)}")
    if sobran:
        problemas.append(f"campos no permitidos: {sorted(sobran)}")
    if problemas:
        return problemas

    # 2) Tipos
    for campo in ("id", "category", "status"):
        if not isinstance(respuesta[campo], str):
            problemas.append(f"{campo} debe ser texto")
    for campo in ("answer", "reason"):
        if respuesta[campo] is not None and not isinstance(respuesta[campo], str):
            problemas.append(f"{campo} debe ser texto o null")
    citadas = respuesta["sources"]
    if not isinstance(citadas, list) or not all(isinstance(f, str) for f in citadas):
        problemas.append("sources debe ser una lista de textos")
    if problemas:
        return problemas

    # 3) Valores permitidos e identificador
    if respuesta["id"] != id_consulta:
        problemas.append(f"id distinto: {respuesta['id']!r}")
    if respuesta["category"] not in categorias:
        problemas.append(f"categoría inválida: {respuesta['category']!r}")
    desconocidas = [f for f in citadas if f not in fuentes]
    if desconocidas:
        problemas.append(f"fuentes desconocidas: {desconocidas}")
    if len(citadas) != len(set(citadas)):
        problemas.append("sources tiene duplicados")

    # 4) Coherencia entre status, answer, reason y sources
    estado, answer, reason = respuesta["status"], respuesta["answer"], respuesta["reason"]
    if estado == "resolved":
        if not answer or not answer.strip():
            problemas.append("resolved sin answer")
        if reason is not None:
            problemas.append("resolved debe tener reason null")
        if not citadas:
            problemas.append("resolved debe citar al menos una fuente")
    elif estado == "needs_review":
        if answer is not None:
            problemas.append("needs_review debe tener answer null")
        if not reason or not reason.strip():
            problemas.append("needs_review sin reason")
    else:
        problemas.append(f"status inválido: {estado!r}")
    return problemas


def registro_error(id_consulta, motivo, anterior):
    """Arma el registro de un fallo técnico. Cuenta los intentos para que se vea
    que los reintentos son limitados (uno por ejecución)."""
    intentos = anterior.get("attempts", 0) + 1 if anterior else 1
    return {"id": id_consulta, "status": "error", "reason": motivo, "attempts": intentos}


# --- Control de fundamentación -------------------------------------------------
# Un "dato" es un correo o un número (con hora opcional, como 19:00).
PATRON_DATO = r"[\w.+-]+@[\w.-]+\w|\d+(?::\d+)?"
# La base puede escribir números con letras ("ocho semanas"); se pasan a cifras para comparar.
NUMEROS_EN_LETRAS = {"dos": "2", "tres": "3", "cuatro": "4", "cinco": "5", "seis": "6", "siete": "7",
                     "ocho": "8", "nueve": "9", "diez": "10", "once": "11", "doce": "12"}


def normalizar(dato):
    """'09:00' y '9:00' son el mismo dato: se quitan los ceros de adelante."""
    return dato.lstrip("0") or "0"


def datos_del_texto(texto):
    """Conjunto con los datos COMPLETOS de un texto, incluidos los números escritos con letras."""
    datos = {normalizar(dato) for dato in re.findall(PATRON_DATO, texto)}
    for palabra in re.findall(r"\w+", texto.lower()):
        if palabra in NUMEROS_EN_LETRAS:
            datos.add(NUMEROS_EN_LETRAS[palabra])
    return datos


def datos_sin_respaldo(respuesta, secciones):
    """Devuelve los datos de una respuesta resolved que NO aparecen en las secciones citadas.
    Compara datos completos: '6' no se confunde con '16', ni '9:00' con '19:00'.
    Lista vacía = todo respaldado. No cambia el estado: solo deja un aviso para quien revisa."""
    if respuesta.get("status") != "resolved" or not respuesta.get("answer"):
        return []
    texto_fuentes = " ".join(secciones.get(fuente, "") for fuente in respuesta.get("sources", []))
    en_fuentes = datos_del_texto(texto_fuentes)
    faltan = []
    for dato in re.findall(PATRON_DATO, respuesta["answer"]):
        if normalizar(dato) not in en_fuentes and dato not in faltan:
            faltan.append(dato)
    return faltan


# --- Envío por bloques --------------------------------------------------------
def armar_pedido(bloque, config, categorias, fuentes):
    """El pedido que recibe el Webhook de n8n: varias consultas juntas y los datos de la base."""
    return {
        "archivo_base": Path(config["knowledge_file"]).name,   # n8n la lee de /files/knowledge/
        "categorias": categorias,
        "fuentes": fuentes,
        "consultas": [{"id": id_consulta, "question": pregunta} for id_consulta, pregunta in bloque],
    }


def todas_en_error(bloque, motivo, estado):
    """Cuando falla el pedido entero, todas las consultas del bloque quedan en error
    y se reintentan en la próxima ejecución."""
    return {id_consulta: registro_error(id_consulta, motivo, estado.get(id_consulta))
            for id_consulta, _ in bloque}


def procesar_bloque(bloque, config, categorias, fuentes, estado):
    """Manda un bloque de consultas en UN pedido a n8n y devuelve {id: registro a guardar}.
    'bloque' es una lista de pares (id, pregunta)."""
    try:
        respuesta = call_n8n(config["webhook_url"], armar_pedido(bloque, config, categorias, fuentes))
    except WebhookError as exc:
        return todas_en_error(bloque, f"Fallo técnico al llamar a n8n: {exc}", estado)
    resultados = respuesta.get("resultados")
    if not isinstance(resultados, list):
        return todas_en_error(bloque, "Respuesta fuera de contrato: falta la lista 'resultados'", estado)

    # n8n devuelve un resultado por consulta: los buscamos por id, no por posición.
    por_id = {r.get("id"): r for r in resultados if isinstance(r, dict)}
    registros = {}
    for id_consulta, _ in bloque:
        anterior = estado.get(id_consulta)
        resultado = por_id.get(id_consulta)
        if resultado is None:
            registros[id_consulta] = registro_error(
                id_consulta, "n8n no devolvió resultado para esta consulta.", anterior)
        elif "fallo" in resultado:
            # n8n solo avisa el fallo técnico (por ejemplo, Gemini saturado después de los
            # reintentos). El estado "error" lo pone Python, como pide la especificación.
            registros[id_consulta] = registro_error(
                id_consulta, f"Fallo técnico en n8n: {resultado['fallo']}", anterior)
        else:
            problemas = validar_respuesta(resultado, id_consulta, categorias, fuentes)
            if problemas:
                registros[id_consulta] = registro_error(
                    id_consulta, "Respuesta fuera de contrato: " + "; ".join(problemas), anterior)
            else:
                registros[id_consulta] = resultado
    return registros


# --- Guardar y mostrar --------------------------------------------------------
def anotar(estado, ruta_estado, id_consulta, registro, pregunta, secciones):
    """Guarda el registro de una consulta (se guarda de a una, para no perder lo hecho)
    y muestra su línea. Devuelve True si quedó un AVISO de datos sin respaldo."""
    sin_respaldo = datos_sin_respaldo(registro, secciones)
    if sin_respaldo:
        registro["alerta_fuentes"] = sin_respaldo
    registro["question"] = pregunta
    registro["processed_at"] = datetime.now().isoformat(timespec="seconds")
    estado[id_consulta] = registro
    guardar_estado(estado, ruta_estado)
    detalle = registro.get("answer") or registro.get("reason")
    print(f"  [{registro['status']:<12}] {id_consulta}: {detalle}")
    if sin_respaldo:
        print(f"                 AVISO: no aparecen en las fuentes citadas: {', '.join(sin_respaldo)}")
    return bool(sin_respaldo)


def guardar_tiempos(ruta_csv, carpeta, consultas, pedidos, segundos, errores):
    """Agrega una línea al CSV de tiempos (separador ; y coma decimal, para abrirlo con Excel)."""
    nuevo = not ruta_csv.exists()
    with open(ruta_csv, "a", encoding="utf-8") as archivo:
        if nuevo:
            archivo.write("fecha;carpeta;consultas;pedidos_a_n8n;segundos;errores\n")
        texto_segundos = f"{segundos:.1f}".replace(".", ",")
        fecha = datetime.now().isoformat(timespec="seconds")
        archivo.write(f"{fecha};{carpeta};{consultas};{pedidos};{texto_segundos};{errores}\n")


def main():
    # En Windows la consola puede no tener todos los caracteres: en lugar de cortar el programa
    # en medio de una ejecución, un carácter que no se puede mostrar sale como "?".
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    config = cargar_config(sys.argv[1] if len(sys.argv) > 1 else "config.json")
    ruta_estado = config["state_file"]
    try:
        estado = cargar_estado(ruta_estado)
    except EstadoCorruptoError as exc:
        print(f"ERROR: {exc}")
        print("No se procesó nada y el archivo no se modificó. Revísenlo o restauren una copia.")
        sys.exit(1)

    carpeta = Path(config["inbox_dir"])
    if not carpeta.is_dir():
        sys.exit(f"No existe la carpeta de consultas {carpeta} (revisar inbox_dir en la configuración).")
    ruta_base, secciones, fuentes, categorias = datos_de_la_base(config)

    archivos = sorted(carpeta.glob("*.txt"))
    contador = {"resolved": 0, "needs_review": 0, "error": 0, "omitidas": 0}
    alertas = 0
    print(f"Consultas en {carpeta}: {len(archivos)}   Estado: {ruta_estado}   Base: {ruta_base.name}")
    print(f"Fuentes leídas de la base: {', '.join(fuentes)}\n")
    inicio = time.perf_counter()

    # 1) Separar: las terminadas se omiten; las vacías o ilegibles quedan en error sin enviarse.
    pendientes = []
    for ruta in archivos:
        id_consulta = ruta.stem
        anterior = estado.get(id_consulta)
        if anterior and anterior.get("status") in ESTADOS_FINALES:
            contador["omitidas"] += 1
            print(f"  [omitida]      {id_consulta}: ya estaba {anterior['status']}")
            continue
        try:
            pregunta = leer_consulta(ruta)
            motivo = None if pregunta else "La consulta está vacía: no se envió a n8n."
        except UnicodeDecodeError:
            pregunta, motivo = "", "El archivo no está en UTF-8: no se envió a n8n."
        if motivo:
            alertas += anotar(estado, ruta_estado, id_consulta,
                              registro_error(id_consulta, motivo, anterior), pregunta, secciones)
            contador["error"] += 1
        else:
            pendientes.append((id_consulta, pregunta))

    # 2) Enviar: un pedido a n8n por cada bloque de hasta block_size consultas.
    tamano = config["block_size"]
    bloques = [pendientes[i:i + tamano] for i in range(0, len(pendientes), tamano)]
    for numero, bloque in enumerate(bloques, start=1):
        if numero > 1 and config["pause_seconds"]:
            time.sleep(config["pause_seconds"])
        comienzo = time.perf_counter()
        registros = procesar_bloque(bloque, config, categorias, fuentes, estado)
        print(f"Bloque {numero} de {len(bloques)}: {len(bloque)} consultas en {time.perf_counter() - comienzo:.1f} s")
        for id_consulta, pregunta in bloque:
            registro = registros[id_consulta]
            alertas += anotar(estado, ruta_estado, id_consulta, registro, pregunta, secciones)
            contador[registro["status"]] += 1

    total = time.perf_counter() - inicio
    print(f"\nResumen: {contador}")
    print(f"Solicitudes enviadas a n8n en esta ejecución: {len(bloques)} "
          f"({len(pendientes)} consultas en bloques de hasta {tamano})")
    print(f"Respuestas con datos que no aparecen en sus fuentes: {alertas}")
    print(f"Tiempo total: {total:.1f} s")
    if pendientes:
        ruta_tiempos = Path(ruta_estado).with_name("tiempos.csv")
        guardar_tiempos(ruta_tiempos, carpeta.name, len(pendientes), len(bloques), total, contador["error"])
        print(f"Tiempos: {ruta_tiempos}")
    nombre = "tablero.html" if Path(ruta_estado).stem == "state" else f"tablero_{Path(ruta_estado).stem}.html"
    print(f"Tablero: {generar_tablero(estado, ruta_base, Path(ruta_estado).with_name(nombre))}")


if __name__ == "__main__":
    main()
