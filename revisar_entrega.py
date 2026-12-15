"""
Revisa la entrega antes de subirla (Tarea 6).

Uso:
    python revisar_entrega.py

Comprueba que:
  1. estén los archivos que pide la consigna;
  2. no haya archivos que no se entregan (config.json, estado, base de datos de n8n, .env);
  3. no haya claves ni secretos en el texto (claves de Google, tokens, contraseñas);
  4. workflow.json no traiga credenciales;
  5. los correos que aparecen sean ficticios (dominios .example o .test).

Termina con código 1 si encuentra algún problema. Solo usa la biblioteca estándar.
"""

import fnmatch
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).parent

OBLIGATORIOS = [
    "README.md", "processor.py", "http_client.py", "compose.yaml", "config.example.json",
    "workflow.json", "knowledge/knowledge_base.md", "docs/diseno.md", "docs/bitacora.md",
    "docs/pruebas.md", "presentacion/README.md",
]
NO_ENTREGAR = ["config.json", "data/state.json", "database.sqlite", ".env"]

# Patrones de secretos: clave de Google (empieza con AIza), "Bearer <token>" y claves asignadas a un valor.
SECRETOS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{30,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._\-]{20,}"),
    re.compile(r"""["']?(api_?key|password|secret|token)["']?\s*[:=]\s*["'][^"'\s]{8,}["']""", re.I),
]
CORREO = re.compile(r"[\w.+-]+@([\w-]+\.)+[A-Za-z]{2,}")
DOMINIOS_FICTICIOS = (".example", ".test", "example.com")
EXTENSIONES = {".py", ".md", ".json", ".txt", ".yaml", ".yml", ".html"}

problemas = []


def ignorado_por_git(nombre):
    """True si una línea de .gitignore excluye el archivo (o sea, git no lo sube).
    Lee .gitignore directamente: funciona aunque todavía no se haya hecho 'git init'."""
    ruta = RAIZ / ".gitignore"
    if not ruta.is_file():
        return False
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        patron = linea.strip()
        if patron and not patron.startswith(("#", "!")) and fnmatch.fnmatch(nombre, patron):
            return True
    return False


def revisar():
    print("Archivos obligatorios:")
    for nombre in OBLIGATORIOS:
        existe = (RAIZ / nombre).is_file()
        print(f"  {'OK   ' if existe else 'FALTA'} {nombre}")
        if not existe:
            problemas.append(f"falta {nombre}")
    consultas = sorted((RAIZ / "inbox").glob("consulta_*.txt"))
    print(f"  {'OK   ' if consultas else 'FALTA'} inbox/consulta_*.txt ({len(consultas)} archivos)")
    if not consultas:
        problemas.append("no hay consultas en inbox/")

    print("\nArchivos que NO se entregan:")
    for nombre in NO_ENTREGAR:
        if not (RAIZ / nombre).exists():
            continue
        if ignorado_por_git(nombre):
            print(f"  AVISO {nombre} existe, pero .gitignore lo excluye: no se sube al repositorio")
        else:
            print(f"  FALLA {nombre} está en la carpeta y git lo subiría")
            problemas.append(f"{nombre} presente")
    print("  (revisado)")

    print("\nSecretos y correos reales:")
    for ruta in sorted(RAIZ.rglob("*")):
        relativa = ruta.relative_to(RAIZ)
        if not ruta.is_file() or ruta.suffix not in EXTENSIONES or ruta.name == Path(__file__).name:
            continue
        if any(parte in (".git", "__pycache__", "data") for parte in relativa.parts):
            continue
        texto = ruta.read_text(encoding="utf-8", errors="replace")
        for patron in SECRETOS:
            for encontrado in patron.finditer(texto):
                problemas.append(f"posible secreto en {relativa}: {encontrado.group(0)[:12]}…")
        for encontrado in CORREO.finditer(texto):
            correo = encontrado.group(0)
            if not correo.endswith(DOMINIOS_FICTICIOS):
                problemas.append(f"correo que no parece ficticio en {relativa}: {correo}")
    print("  (revisado)")

    print("\nworkflow.json:")
    try:
        workflow = json.loads((RAIZ / "workflow.json").read_text(encoding="utf-8"))
        con_credencial = [n["name"] for n in workflow.get("nodes", []) if n.get("credentials")]
        if con_credencial:
            problemas.append("workflow.json trae credenciales en: " + ", ".join(con_credencial))
        else:
            print("  OK    sin credenciales (se elige la credencial al importarlo)")
    except (OSError, json.JSONDecodeError) as exc:
        problemas.append(f"workflow.json no se puede leer: {exc}")

    print()
    if problemas:
        print("PROBLEMAS ENCONTRADOS:")
        for problema in problemas:
            print(f"  - {problema}")
        sys.exit(1)
    print("Entrega revisada: sin problemas.")


if __name__ == "__main__":
    revisar()
