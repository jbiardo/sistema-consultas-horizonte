"""
Verificación del entorno (Tarea 1: Preparar y verificar el entorno).

Comprueba en un solo paso lo que pide la guía de inicio:
  1. Python 3.11 o posterior.
  2. Docker Compose v2 o posterior.
  3. El servicio n8n iniciado con compose.yaml.
  4. n8n en la versión 2.46.5.
  5. n8n accesible en http://localhost:5678.
  6. La base de conocimiento en /files/knowledge/knowledge_base.md.
  7. Que esa carpeta sea de solo lectura dentro del contenedor.

La credencial de Gemini NO se puede comprobar desde acá (está protegida dentro de n8n):
se verifica a mano: n8n la prueba sola al guardarla y muestra un aviso verde si la conexión funciona.

Uso, desde la carpeta que tiene compose.yaml, con Docker iniciado:
    python verificar_entorno.py        (Windows)
    python3 verificar_entorno.py       (Linux, macOS, WSL)

No lee ni muestra claves. Solo usa la biblioteca estándar.
"""

import platform
import subprocess
import sys
import urllib.request
from datetime import datetime

VERSION_N8N = "2.46.5"
URL_N8N = "http://localhost:5678/healthz"
ARCHIVO_BASE = "/files/knowledge/knowledge_base.md"

resultados = []   # lista de (estado, comprobación, detalle)


def anotar(estado, comprobacion, detalle):
    """Guarda y muestra el resultado de una comprobación. estado: OK, FALLA o AVISO."""
    resultados.append((estado, comprobacion, detalle))
    print(f"[{estado:<5}] {comprobacion}: {detalle}")


def ejecutar(comando):
    """Ejecuta un comando y devuelve (código de salida, texto de salida).
    Si el programa no existe (por ejemplo, Docker no instalado), devuelve código 127."""
    try:
        r = subprocess.run(comando, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        return r.returncode, (r.stdout + r.stderr).strip()
    except FileNotFoundError:
        return 127, f"no se encontró el programa '{comando[0]}'"
    except subprocess.TimeoutExpired:
        return 124, "el comando tardó más de 60 segundos"


def verificar_python():
    version = platform.python_version()
    if sys.version_info >= (3, 11):
        anotar("OK", "Python", f"versión {version}")
    else:
        anotar("FALLA", "Python", f"versión {version}; se necesita 3.11 o posterior")


def verificar_compose():
    codigo, salida = ejecutar(["docker", "compose", "version", "--short"])
    if codigo != 0:
        anotar("FALLA", "Docker Compose", f"no disponible ({salida})")
        return False
    version = salida.lstrip("v")
    mayor = int(version.split(".")[0]) if version[:1].isdigit() else 0
    if mayor >= 2:
        anotar("OK", "Docker Compose", f"versión {version}")
        return True
    anotar("FALLA", "Docker Compose", f"versión {version}; se necesita v2 o posterior")
    return False


def verificar_servicio():
    codigo, salida = ejecutar(["docker", "compose", "ps", "--status", "running", "--services"])
    if codigo != 0:
        anotar("FALLA", "Servicio n8n", f"no se pudo consultar Docker. ¿Está iniciado? ({salida[:120]})")
        return False
    if "n8n" in salida.split():
        anotar("OK", "Servicio n8n", "en ejecución")
        return True
    anotar("FALLA", "Servicio n8n", "no está en ejecución. Ejecutar: docker compose up -d --wait")
    return False


def verificar_version_n8n():
    codigo, salida = ejecutar(["docker", "compose", "exec", "-T", "n8n", "n8n", "--version"])
    version = salida.strip().splitlines()[-1] if salida.strip() else ""
    if codigo == 0 and version == VERSION_N8N:
        anotar("OK", "Versión de n8n", version)
    elif codigo == 0:
        anotar("FALLA", "Versión de n8n", f"{version}; se esperaba {VERSION_N8N} (usar el compose.yaml del starter)")
    else:
        anotar("FALLA", "Versión de n8n", f"no se pudo leer ({salida[:120]})")


def verificar_acceso_web():
    try:
        with urllib.request.urlopen(URL_N8N, timeout=10) as respuesta:
            if respuesta.status == 200:
                anotar("OK", "n8n accesible", "http://localhost:5678 responde")
                return
            anotar("FALLA", "n8n accesible", f"respondió HTTP {respuesta.status}")
    except OSError as exc:
        anotar("FALLA", "n8n accesible", f"no responde en http://localhost:5678 ({exc})")


def verificar_base():
    codigo, salida = ejecutar(["docker", "compose", "exec", "-T", "n8n", "ls", "-l", ARCHIVO_BASE])
    if codigo == 0:
        anotar("OK", "Base de conocimiento", f"disponible en {ARCHIVO_BASE}")
    else:
        anotar("FALLA", "Base de conocimiento", f"no aparece en {ARCHIVO_BASE}. ¿Existe knowledge/knowledge_base.md?")


def verificar_solo_lectura():
    """Intenta crear un archivo en la carpeta montada: tiene que FALLAR (es de solo lectura)."""
    prueba = "/files/knowledge/.prueba_escritura"
    codigo, _ = ejecutar(["docker", "compose", "exec", "-T", "n8n", "touch", prueba])
    if codigo != 0:
        anotar("OK", "Solo lectura", "n8n no puede modificar la documentación")
    else:
        ejecutar(["docker", "compose", "exec", "-T", "n8n", "rm", "-f", prueba])
        anotar("FALLA", "Solo lectura", "se pudo escribir en /files/knowledge; revisar ':ro' en compose.yaml")


def main():
    if hasattr(sys.stdout, "reconfigure"):   # igual que en processor.py: un carácter raro no corta la salida
        sys.stdout.reconfigure(errors="replace")
    print("Verificación del entorno — Centro Horizonte\n")
    verificar_python()
    if verificar_compose() and verificar_servicio():
        verificar_version_n8n()
        verificar_acceso_web()
        verificar_base()
        verificar_solo_lectura()
    anotar("AVISO", "Credencial de Gemini",
           "comprobar a mano: en n8n, Credentials, abrir la credencial y guardar; tiene que aparecer el aviso verde")

    fallas = [r for r in resultados if r[0] == "FALLA"]
    print("\n" + ("Entorno listo." if not fallas else f"Hay {len(fallas)} problema(s) para resolver."))

    # Bloque para pegar en docs/bitacora.md (no contiene claves)
    print("\n--- Para copiar en la bitácora ---")
    print(f"Verificación del entorno: {datetime.now():%Y-%m-%d %H:%M} · {platform.system()} {platform.release()}")
    for estado, comprobacion, detalle in resultados:
        print(f"- {estado}: {comprobacion} — {detalle}")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
