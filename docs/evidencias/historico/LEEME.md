# Evidencias históricas (2026-12-05)

Estos estados son de la **primera versión** del procesador (antes de la Tarea 2). Se conservan para la
bitácora, pero **no** reflejan las reglas actuales:

- `pruebas_tecnicas_state.json`: la consulta vacía (`tec_04_vacia_bom`) figura como `needs_review`. La Tarea 2
  pidió registrarla como `error` sin enviarla, y así funciona ahora (ver `../mejora/comprobaciones_tecnicas.txt`).
- `circuito_con_simulador_state.json`: el inbox tenía entonces 15 consultas (las 12 del starter y las 3 propias).
  Hoy las propias están en `casos_adicionales/`.

Las dos se obtuvieron con n8n 2.46.5 y un Gemini **simulado** (respuestas fijas), no con Gemini real.
