"""
Compara dos archivos de estado (antes y después de una mejora) y muestra una tabla
en Markdown para pegar en docs/pruebas.md.

Uso:
    python comparar.py docs/evidencias/estado_antes.json docs/evidencias/estado_despues.json

Opcionalmente se puede indicar el archivo de esperados (JSON {id: estado_esperado}):
    python comparar.py antes.json despues.json docs/evidencias/esperados.json
"""

import json
import sys


def cargar(ruta):
    with open(ruta, encoding="utf-8") as archivo:
        return json.load(archivo)


def resumen(registro):
    """Texto corto de un resultado: estado, categoría y fuentes."""
    if not registro:
        return "—"
    fuentes = ", ".join(registro.get("sources") or [])
    return f"{registro.get('status')} · {registro.get('category', '-')} · [{fuentes}]"


def main():
    if len(sys.argv) < 3:
        sys.exit("Uso: python comparar.py estado_antes.json estado_despues.json [esperados.json]")
    antes, despues = cargar(sys.argv[1]), cargar(sys.argv[2])
    esperados = cargar(sys.argv[3]) if len(sys.argv) > 3 else {}

    print("| Consulta | Esperado | Antes | Después | ¿Cambió el estado? |")
    print("|---|---|---|---|---|")
    aciertos_antes = aciertos_despues = 0
    comparadas = sorted(set(antes) | set(despues))
    con_esperado = sum(1 for id_consulta in comparadas if id_consulta in esperados)
    for id_consulta in comparadas:
        a, d = antes.get(id_consulta, {}), despues.get(id_consulta, {})
        esperado = esperados.get(id_consulta, "")
        cambio = "sí" if a.get("status") != d.get("status") else "no"
        print(f"| {id_consulta} | {esperado} | {resumen(a)} | {resumen(d)} | {cambio} |")
        aciertos_antes += esperado != "" and a.get("status") == esperado
        aciertos_despues += esperado != "" and d.get("status") == esperado

    if esperados:
        print(f"\nCoinciden con el estado esperado: antes {aciertos_antes}/{con_esperado}, "
              f"después {aciertos_despues}/{con_esperado}")


if __name__ == "__main__":
    main()
