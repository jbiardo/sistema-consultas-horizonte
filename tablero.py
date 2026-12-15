"""
Tablero de revisión (funcionalidad distintiva del equipo).

Genera data/tablero.html a partir del estado. Para cada consulta muestra:
  - un semáforo: resolved (verde), needs_review (amarillo), error (rojo);
  - la respuesta o el motivo de la derivación;
  - las FUENTES citadas, y al hacer clic, el texto de esa sección de la base de conocimiento.

Así la persona que revisa puede comprobar en segundos si una respuesta automática
está realmente respaldada por la documentación. Primero aparece lo que necesita a una persona.
Solo usa la biblioteca estándar: el HTML se arma como texto.
"""

import html
import re
import unicodedata
from datetime import datetime
from pathlib import Path

# estado: (texto visible, color de fondo, color de borde)
ESTILOS = {
    "needs_review": ("Revisión humana", "#fff8e1", "#b7791f"),
    "error": ("Error técnico", "#fdecea", "#c62828"),
    "resolved": ("Resuelta", "#e8f5e9", "#2e7d32"),
}
ORDEN = ["needs_review", "error", "resolved"]   # primero lo que necesita a una persona


def identificador(titulo):
    """Pasa un título a identificador: 'Fuente: Préstamos y renovaciones' -> 'prestamos_y_renovaciones'."""
    titulo = titulo.replace("Fuente:", "")
    sin_tildes = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sin_tildes.lower()).strip("_")


def leer_secciones(ruta_conocimiento):
    """Devuelve {id_fuente: texto} con las secciones de la base de conocimiento.
    Sirve para bases con distinto formato:
      - cada sección empieza con un título '## ...';
      - si la sección tiene una línea 'ID: `x`', el identificador es x;
        si no la tiene, se arma con el título ('## Horarios de atención' -> horarios_de_atencion);
      - si la base no tiene ningún título '## ', todo el documento es una sola fuente: 'documento'."""
    texto = Path(ruta_conocimiento).read_text(encoding="utf-8-sig")
    partes = re.split(r"^## +", texto, flags=re.M)
    secciones = {}
    for parte in partes[1:]:                       # partes[0] es lo que está antes del primer título
        titulo, _, cuerpo = parte.partition("\n")
        con_id = re.search(r"^ID: `(\w+)`[ \t]*$", cuerpo, re.M)
        if con_id:
            clave = con_id.group(1)
            cuerpo = cuerpo.replace(con_id.group(0), "", 1)
        else:
            clave = identificador(titulo)
        if clave:
            secciones[clave] = cuerpo.strip()
    if not secciones and texto.strip():
        secciones["documento"] = texto.strip()
    return secciones


def tarjeta(registro, secciones):
    """HTML de la tarjeta de una consulta."""
    e = html.escape   # evita que el texto de una consulta "rompa" la página
    estado = registro.get("status", "error")
    texto_estado, fondo, borde = ESTILOS.get(estado, ESTILOS["error"])

    partes = [
        f'<article class="tarjeta" data-estado="{e(estado)}" style="border-left-color:{borde}">',
        f'<div class="cabecera"><span class="id">{e(registro.get("id", "?"))}</span>'
        f'<span class="cat">{e(registro.get("category") or "-")}</span>'
        f'<span class="estado" style="background:{fondo};color:{borde}">{texto_estado}</span></div>',
        f'<p class="pregunta">{e(registro.get("question") or "(consulta vacía)")}</p>',
    ]
    if registro.get("answer"):
        partes.append(f'<p><b>Respuesta:</b> {e(registro["answer"])}</p>')
    if registro.get("alerta_fuentes"):
        partes.append('<p class="alerta" style="background:#fff3cd;padding:4px 8px;border-radius:4px">'
                      '<b>⚠ Revisar:</b> estos datos de la respuesta no aparecen en las fuentes citadas: '
                      f'{e(", ".join(registro["alerta_fuentes"]))}</p>')
    if registro.get("reason"):
        etiqueta = "Fallo técnico" if estado == "error" else "Motivo de la derivación"
        partes.append(f'<p><b>{etiqueta}:</b> {e(registro["reason"])}</p>')
    if estado == "error":
        partes.append(f'<p class="nota">Intentos: {registro.get("attempts", 1)}. '
                      'Se reintenta en la próxima ejecución.</p>')

    fuentes = registro.get("sources") or []
    if fuentes:
        partes.append('<div class="fuentes"><b>Fuentes citadas:</b>')
        for fuente in fuentes:
            evidencia = secciones.get(fuente, "(sección no encontrada en la base)")
            partes.append(f'<details><summary>{e(fuente)}</summary><p>{e(evidencia)}</p></details>')
        partes.append('</div>')
    elif estado != "error":
        partes.append('<p class="nota">Sin fuentes citadas.</p>')

    partes.append(f'<p class="fecha">Procesada: {e(registro.get("processed_at", ""))}</p></article>')
    return "\n".join(partes)


def nombre_institucion(ruta_conocimiento):
    """Nombre para el título del tablero: la primera línea '# ...' de la base, hasta el primer
    ' - ' ('Centro Horizonte'). Así el tablero también sirve con la base de otra institución."""
    for linea in Path(ruta_conocimiento).read_text(encoding="utf-8-sig").splitlines():
        if linea.startswith("# "):
            return linea[2:].split(" - ")[0].strip()
    return "Consultas"


def generar_tablero(estado, ruta_conocimiento, ruta_salida):
    """Crea el archivo HTML y devuelve su ruta."""
    secciones = leer_secciones(ruta_conocimiento)
    registros = sorted(estado.values(),
                       key=lambda r: (ORDEN.index(r.get("status")) if r.get("status") in ORDEN else 1, r.get("id", "")))

    cuenta = {e: sum(1 for r in registros if r.get("status") == e) for e in ORDEN}
    botones = [f'<button onclick="filtrar(\'todas\')">Todas ({len(registros)})</button>']
    for estado_nombre in ORDEN:
        texto, _, borde = ESTILOS[estado_nombre]
        botones.append(f'<button style="border-color:{borde}" onclick="filtrar(\'{estado_nombre}\')">'
                       f'{texto} ({cuenta[estado_nombre]})</button>')

    pagina = PLANTILLA.format(
        nombre=html.escape(nombre_institucion(ruta_conocimiento)),
        fecha=datetime.now().strftime("%d/%m/%Y %H:%M"),
        botones="\n".join(botones),
        tarjetas="\n".join(tarjeta(r, secciones) for r in registros) or "<p>Todavía no hay resultados.</p>",
    )
    ruta = Path(ruta_salida)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(pagina, encoding="utf-8")
    return ruta


# Las llaves dobles {{ }} son llaves reales de CSS y JavaScript;
# las simples { } son los lugares que completa .format().
PLANTILLA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{nombre} - Tablero de revisión</title>
<style>
  body {{ font-family: Arial, Helvetica, sans-serif; background: #f4f5f7; color: #222; margin: 0; }}
  header {{ background: #1f2937; color: #fff; padding: 18px 32px; }}
  header h1 {{ margin: 0; font-size: 22px; }}
  header p {{ margin: 4px 0 0; color: #cbd5e1; font-size: 14px; }}
  main {{ max-width: 920px; margin: 24px auto; padding: 0 16px; }}
  .filtros button {{ background: #fff; border: 2px solid #9ca3af; border-radius: 6px; padding: 8px 14px;
                     margin: 0 8px 16px 0; cursor: pointer; font-size: 14px; }}
  .filtros button:hover {{ background: #e5e7eb; }}
  .tarjeta {{ background: #fff; border-left: 6px solid; border-radius: 6px; padding: 14px 18px;
              margin-bottom: 14px; box-shadow: 0 1px 3px rgba(0,0,0,.12); }}
  .cabecera {{ display: flex; gap: 12px; align-items: center; }}
  .id {{ font-family: monospace; color: #6b7280; }}
  .cat {{ font-size: 12px; color: #374151; background: #eef0f3; padding: 2px 8px; border-radius: 10px; }}
  .estado {{ margin-left: auto; font-weight: bold; font-size: 13px; padding: 3px 10px; border-radius: 12px; }}
  .pregunta {{ font-size: 17px; font-weight: bold; }}
  .fuentes details {{ margin: 6px 0 0 8px; }}
  .fuentes summary {{ cursor: pointer; font-family: monospace; color: #1d4ed8; }}
  .fuentes details p {{ background: #f9fafb; border-left: 3px solid #9ca3af; padding: 8px 12px; margin: 6px 0; }}
  .nota {{ color: #6b7280; font-size: 14px; }}
  .fecha {{ color: #9ca3af; font-size: 12px; margin-bottom: 0; }}
</style>
</head>
<body>
<header>
  <h1>{nombre} · Tablero de revisión de consultas</h1>
  <p>Hacé clic en una fuente para ver el texto de la documentación que respalda la decisión · Actualizado: {fecha}</p>
</header>
<main>
<div class="filtros">
{botones}
</div>
{tarjetas}
</main>
<script>
  // Muestra solo las tarjetas del estado elegido
  function filtrar(estado) {{
    for (const t of document.querySelectorAll('.tarjeta')) {{
      t.style.display = (estado === 'todas' || t.dataset.estado === estado) ? '' : 'none';
    }}
  }}
</script>
</body>
</html>
"""
