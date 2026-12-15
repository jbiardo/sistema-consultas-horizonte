# Bitácora del equipo

> Registro de las sesiones reales de trabajo, en orden, con fecha y hora.
>
> **Resumen del recorrido:** prototipo (29/11) → versión 1 sobre el starter oficial (5–6/12) → instalación con Docker y Gemini real (7–8/12) → clase de consulta y medición de la versión 1 (13/12) → versión 2 por bloques y genérica, mediciones con Gemini real y unificación en una sola versión (14/12).

**Integrantes:** Joaquin Biardo · Tamara Rodriguez · Valeria Sinibaldi

## Integrantes y acuerdos

| Integrante | Responsabilidad inicial | Revisa el trabajo de |
| --- | --- | --- |
| Joaquin Biardo | Procesador Python y pruebas automáticas | Tamara Rodriguez y Valeria Sinibaldi |
| Tamara Rodriguez | Workflow de n8n, credencial y entorno Docker | Joaquin Biardo y Valeria Sinibaldi |
| Valeria Sinibaldi | Registro de pruebas, comparación de la mejora y tablero | Joaquin Biardo y Tamara Rodriguez |

- **Repositorio:** <https://github.com/jbiardo/sistema-consultas-horizonte>
- **Canal de comunicación:** Discord
- **Revisión entre pares:** los tres revisamos el trabajo de todos; antes de dar un cambio por terminado, quien revisa ejecuta `python -m unittest discover -s tests` y lee los cambios.
- **Forma de trabajo:** las tareas las hicimos los tres juntos, coordinando por Discord. Todo se instaló y se ejecutó en la computadora de Tamara, porque las de Joaquin y Valeria eran muy lentas para correr Docker con n8n.

## Contribuciones

Lo que hizo cada integrante, qué revisó y qué puede explicar en la defensa.

| Integrante | Qué hizo (archivos, tareas, sesiones) | Qué revisó de otro | Qué puede explicar en la defensa |
| --- | --- | --- | --- |
| Joaquin Biardo | Participó en todas las tareas con el equipo; se encargó especialmente del procesador Python (processor.py) y de las pruebas automáticas | El workflow de n8n (Tamara) y el registro de pruebas y la comparación (Valeria) | processor.py: envío por bloques, validación del contrato, estado, errores y reintentos; las pruebas automáticas |
| Tamara Rodriguez | Participó en todas las tareas con el equipo; se encargó especialmente del workflow de n8n, la credencial de Gemini y el entorno Docker | El procesador Python (Joaquin) y el registro de pruebas y la comparación (Valeria) | El flujo de n8n: bloque, bucle, reintento, rama de error y prompt genérico; la instalación con Docker |
| Valeria Sinibaldi | Participó en todas las tareas con el equipo; se encargó especialmente del registro de pruebas, la comparación de la mejora y el tablero | El procesador Python (Joaquin) y el workflow de n8n (Tamara) | Las mediciones del antes y el después, los resultados, la prueba con otra institución y el tablero |
| Asistente de IA (Claude) | Herramienta de apoyo: generó borradores de código, workflow, pruebas y documentos a partir de lo que le pedimos, los probó en un entorno simulado y nos guió en la instalación y las mediciones | — | — (no participa en la defensa) |

## Decisiones principales

| Decisión | Por qué | Dónde está el detalle |
| --- | --- | --- |
| Diccionario por id en `data/state.json`, escritura segura | Lo pide la especificación; no se pierde nada si el programa se corta | `docs/diseno.md` → Decisiones |
| `error` solo lo registra Python | Es un fallo técnico, no una decisión del modelo | Decisiones · Tarea 2 |
| Consulta vacía → `error` sin enviarla | Lo pide la Tarea 2 (antes la derivábamos) | Entrada "Tarea 2" |
| Reglas en el mensaje de sistema, base y consulta delimitadas, salida JSON | Menos respuestas mal formadas y defensa contra inyección | Entrada "Tarea 3" |
| Consultas propias fuera del inbox | La línea de base usa solo las doce del starter | Entrada "Tarea 4" |
| Contador de solicitudes enviadas | Evidencia de que no se reenvía lo finalizado | Entrada "Tarea 4" |
| Control de fundamentación (alerta, no cambia el estado) | Contrato válido ≠ contenido respaldado; sin inventar derivaciones | Entrada "Tarea 5" |
| revisar\_entrega.py | Comprobar con un comando que no se suben secretos ni datos reales | Entrada "Tarea 6" |
| Temperatura por defecto en Gemini (antes 0.2) | La guía oficial de Gemini 3 recomienda no bajarla de 1.0 | Entrada "Revisión general" |
| Regla de categoría principal en el prompt | La especificación pide justificar la categoría en consultas con varios temas | Entrada "Revisión general" |
| Control de fundamentación por datos completos (versión 2) | La versión 1 daba avisos falsos y dejaba pasar datos falsos | Entrada "Revisión general" · `docs/pruebas.md` F3 |
| Datos fijos (*mock*) en n8n para repetir pruebas | El simulador no se entrega; así cualquiera repite las pruebas de contrato | Entrada "Revisión general" |
| Medir antes de cambiar (13/12) | La consulta pidió mostrar con números que la mejora demora menos; primero había que saber dónde se iba el tiempo | Entrada "Línea de base" · `docs/pruebas.md` H |
| Envío por bloques de 6 y bucle en n8n | La pausa fija era el 58 % del tiempo y nos pidieron leer por bloque con un flujo no lineal | Entrada "Versión 2" · `docs/diseno.md` |
| Reintento automático en el nodo de Gemini (3 intentos) en lugar de la pausa fija | Los errores eran por saturación momentánea de Gemini; n8n mismo sugería el reintento | Entrada "Versión 2" |
| Prompt genérico; fuentes leídas de la base | Que se pueda cambiar la base y las preguntas sin tocar nada (lo pidió la consulta) | Entradas "Versión 2" y "Unificación" |
| Una sola versión en la carpeta | Tener la versión 1 y la 2 juntas generaba confusión; la 1 queda en el respaldo y en las mediciones | Entrada "Unificación" |

## Uso de IA (resumen)

- **Cómo usamos la IA (Claude):** nos apoyamos en ella para escribir el código, el workflow, y los documentos de la versión 1, para armar la versión 2 a partir de lo que pidieron en la clase de consulta y de nuestras mediciones, y como guía paso a paso en la instalación.
- **Qué hicimos nosotros:** decidimos qué hacer en cada etapa y qué cambiar, instalamos todo con Docker y Gemini real, hicimos las mediciones a mano (corridas, tiempos, Executions y Logs de n8n), escribimos los resultados esperados antes de ejecutar, revisamos lo que generó la IA y probamos cada versión.
- **Cómo se verificó:** 48 pruebas automáticas, corridas con n8n 2.46.5 y Gemini simulado (fallas que con Gemini real no se pueden provocar a pedido) y corridas con **Gemini real** en la computadora de Tamara (12 consultas, 6 preguntas nuevas y la base de otra institución, con cada versión).
- **Qué se corrigió o descartó:** está en cada entrada (por ejemplo, la consulta vacía como `needs_review`, la temperatura 0.2, la primera versión del control de fundamentación, la pausa fija de 4 s y tener dos versiones en la carpeta).

## Registro de trabajo

### 2026-11-29 · Primer prototipo (antes de tener la consigna completa)

- **Fecha y participantes:** 2026-11-29 · Joaquin, Tamara y Valeria · asistente de IA (Claude).
- **Propósito de la sesión:** con las diapositivas 16–20 de la clase (arquitectura y árbol de decisión), probar que el circuito Python → n8n → Gemini era viable.
- **Cambios realizados y evidencia asociada:** prototipo "Asistente de Bedelía" con un tema inventado, un workflow de 13 nodos y un procesador de 279 líneas. Se probó con n8n 2.49.8 instalado por npm y un Gemini simulado.
- **Decisiones y motivos:** construir primero el circuito completo para detectar problemas de integración temprano.
- **Dificultades y cómo se investigaron:** Docker no tenía salida a internet en el entorno de prueba, así que n8n se instaló por npm para probar.
- **Uso de IA o ayuda externa y cómo se verificó:** generamos el código con ayuda de la IA y lo probamos con un simulador y casos de falla (token incorrecto, n8n apagado).

### 2026-12-05 (mañana) · Auditoría del prototipo

- **Fecha y participantes:** 2026-12-05 · Joaquin, Tamara y Valeria · asistente de IA.
- **Propósito de la sesión:** revisar si el prototipo servía antes de seguir.
- **Cambios realizados y evidencia asociada:** ninguno en el código; se listaron problemas.
- **Decisiones y motivos:** no seguir programando hasta tener los documentos oficiales.
- **Dificultades y cómo se investigaron:**
  1. El modelo `gemini-2.5-flash` solo está disponible para cuentas que ya lo usaban (página de *deprecations* de Gemini API) → con una clave nueva daría error.
  2. Un `.txt` guardado con BOM se rechazaba (se reprodujo con un archivo de prueba).
  3. El código era demasiado complejo para defenderlo: unas 110 líneas de JavaScript en n8n y validaciones difíciles de explicar.
- **Uso de IA o ayuda externa y cómo se verificó:** hicimos una revision total de los problemas y sus posibles causas.

### 2026-12-05 (tarde) · Llegó la presentación oficial: primera adaptación

- **Fecha y participantes:** 2026-12-05 · Joaquin, Tamara y Valeria · asistente de IA.
- **Propósito de la sesión:** adaptar el prototipo a las 10 diapositivas de la presentación (estados `resolved`/`needs_review`/`error`, bitácora, `docs/diseno.md`).
- **Cambios realizados y evidencia asociada:** versión intermedia con los estados nuevos, el nodo Basic LLM Chain + Structured Output Parser
- **Decisiones y motivos:** se consideró "Basic LLM Chain" porque es lo que se vio en la clase de n8n.
- **Dificultades y cómo se investigaron:** el Structured Output Parser exige la respuesta dentro de `{"output": {...}}`; se encontró leyendo el código del nodo cuando n8n devolvía "empty response".
- **Uso de IA o ayuda externa y cómo se verificó:** código escrito con ayuda de la IA
- **Material generado que se corrigió o descartó y motivo:** en el tablero, una consulta derivada mostraba como "Respuesta" un texto inventado por la IA → se corrigió para que una respuesta no respaldada nunca se muestre como tal.
- **Próximos pasos y responsables:** conseguir el starter con el contrato JSON (los tres).

### 2026-12-05 (noche) · Starter v0.3.0: reconstrucción del procesador y del workflow

- **Fecha y participantes:** 2026-12-05 · Joaquin, Tamara y Valeria · asistente de IA.
- **Propósito de la sesión:** comparar el trabajo con el starter oficial (README, guía de inicio, especificación técnica, criterios de evaluación) y cumplir el contrato.
- **Cambios realizados y evidencia asociada:**
  - `processor.py` nuevo (biblioteca estándar + `call_n8n`), con estado en `data/state.json`.
  - `workflow.json` nuevo para n8n 2.46.5: Webhook → Leer base → Extraer texto → Google Gemini → Armar respuesta → Responder.
  - `tablero.py` adaptado: muestra el texto de las secciones citadas.
  - `comparar.py` para la comparación antes/después.
  - 24 pruebas automáticas en `tests/`; 3 consultas propias (013–015).
  - Evidencias en `docs/evidencias/`.
- **Decisiones y motivos (alternativas en `docs/diseno.md` → Decisiones):**

| Decisión | Motivo |
| --- | --- |
| Reconstruir el procesador y el workflow en lugar de adaptarlos | El contrato (6 campos, `category`, `sources` por ID), "solo biblioteca estándar" y "`error` lo registra Python" eran incompatibles con el código anterior |
| Usar el `compose.yaml`, la base y el inbox del starter sin modificarlos | Los exige la consigna; se descartaron nuestra base inventada y nuestro compose |
| Quitar el token Bearer | `call_n8n` no envía encabezados; el puerto de n8n solo escucha en `127.0.0.1` |
| Nodo Google Gemini (Message a Model) con salida JSON, en lugar de Basic LLM Chain | Es el nodo de la bibliografía; menos nodos y sin el envoltorio `output` |
| `pause_seconds` entre consultas | Límites por minuto de la capa gratuita, aplicados por proyecto |
| Consulta vacía → `needs_review` decidido por Python | No es un fallo técnico; no tiene sentido gastar cuota |

- **Dificultades y cómo se investigaron:**
  - `npm install n8n@2.46.5` falló por una dependencia de otra plataforma (`@napi-rs/canvas-linux-arm64-musl`); se instaló con `--force` solo para probar fuera de Docker.
  - El nodo de Gemini con "Output Content as JSON" **no** convierte el texto en objeto: se vio en el código del nodo (`responseMimeType`), por eso se agregó el nodo Code "Armar respuesta".
  - Con un ID de credencial fijo, el workflow no importaba limpio en otra instancia: se quitó la referencia y se elige la credencial al importar.
- **Uso de IA o ayuda externa y cómo se verificó:** escribimos el código y los documentos con asistencia de la IA. Se verificó con:
  - 24 pruebas automáticas (Python 3.11 y 3.13);
  - el circuito completo con n8n 2.46.5 y Gemini simulado (15/15 con el contrato);
  - 12 comprobaciones técnicas (`docs/pruebas.md` C);
  - capturas del workflow y del tablero.

* **Falta verificar con Gemini real y con Docker en nuestras computadoras.**

- **Material generado que se corrigió o descartó y motivo:**
  - Se descartaron del primer prototipo: el token, `requests`, la base inventada, el archivo por consulta, que n8n devolviera `error`, y el control de "frase textual" (el contrato pide IDs de sección).
  - Se corrigió la superposición de nodos en el lienzo de n8n (el nodo de Gemini tapaba al siguiente).
- **Próximos pasos y responsables:**
  - [ ] Instalar y verificar el entorno y anotar versión y problemas → ver entrada del 2026-12-06 (responsables: los tres).
  - [ ] Importar `workflow.json`, elegir la credencial, publicar y ejecutar con Gemini real (los tres).
  - [ ] Completar la tabla B de `docs/pruebas.md` y hacer la comparación antes/después (los tres).
  - [ ] Revisar críticamente el código y los documentos: cada integrante explica `processor.py` y el workflow a otro (los tres).
  - [ ] Completar README (integrantes), `presentacion/README.md` y ensayar la demo (los tres).

### 2026-12-06 · Tarea 1: preparar y verificar el entorno

- **Fecha y participantes:** 2026-12-06 · Joaquin, Tamara y Valeria · asistente de IA.
- **Propósito de la sesión:** dejar en cada computadora n8n 2.46.5 accesible, la credencial de Gemini configurada y la documentación disponible en `/files/knowledge/knowledge_base.md`
- **Cambios realizados y evidencia asociada:**
  - `verificar_entorno.py`: comprueba en un comando Python ≥ 3.11, Docker Compose ≥ v2, servicio n8n en ejecución, versión 2.46.5, acceso a http://localhost:5678, la base en el contenedor y que la carpeta sea de solo lectura. Imprime un bloque para pegar en esta bitácora, sin claves.
  - README → "Iniciar n8n y verificar el entorno" y tabla "Si algo no funciona".
- **Decisiones y motivos:**
  - Se agregó la comprobación de **solo lectura** (intenta crear un archivo en `/files/knowledge` y tiene que fallar), porque la consigna exige la documentación montada en ese modo y los comandos de la guía no lo prueban.
  - La credencial **no** se verifica por script: está cifrada dentro de n8n y leerla requeriría manejar la clave. Se comprueba en n8n: al guardar la credencial, n8n prueba la conexión y muestra un aviso verde (en 2.46.5 no hay un botón "Test"; si falla aparece **Retry**).
  - El puerto no se modifica: la guía pide consultar al mentor si 5678 está ocupado.
- **Dificultades y cómo se investigaron:** —
- **Uso de IA o ayuda externa y cómo se verificó:** preparamos con ayuda de la IA `verificar_entorno.py` y la tabla de problemas comunes. El script se probó en 5 situaciones:
  1. Docker instalado pero apagado → FALLA "¿Está iniciado?".
  2. Todo correcto → "Entorno listo." y código 0.
  3. Versión equivocada, sin base y sin solo lectura → tres FALLA con su indicación.
  4. Contenedor encendido pero n8n sin responder → FALLA de acceso.
  5. Docker no instalado → FALLA "no se encontró el programa".

* Los casos 2 a 4 usaron un `docker` simulado y el n8n 2.46.5 real para el acceso web, porque en el entorno de prueba Docker no puede descargar imágenes. **Después lo corrimos en la computadora de Tamara (ver la tabla siguiente).**

- **Material generado que se corrigió o descartó y motivo:** se agregó `encoding="utf-8"` a la lectura de comandos para que en Windows no falle con caracteres especiales.
- **Próximos pasos y responsables:** verificar el entorno en la computadora que usamos (los tres).

**Verificación del entorno** (salida de `python verificar_entorno.py`):

| Computadora | Fecha | Sistema | Python | Docker Compose | n8n | Base en `/files/knowledge` | Solo lectura | Credencial de Gemini |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| La de Tamara (usada por el equipo) | 2026-12-14 19:02 | Windows 11 | 3.15.2 | 5.5.1 | 2.46.5, en ejecución | OK | OK | La de Joaquin: OK (probada con Gemini real) |

Las computadoras de Joaquin y Valeria eran muy lentas para correr Docker con n8n, así que el entorno se instaló y se verificó solo en la de Tamara. Se usó una sola credencial de Gemini, la de Joaquin, configurada en ese n8n.

**Problemas de configuración encontrados y cómo se resolvieron:**

| Fecha | Integrante | Problema (mensaje exacto) | Causa | Solución |
| --- | --- | --- | --- | --- |
| 2026-12-07/08 | Los tres | `no configuration file provided` | La terminal estaba en la carpeta de afuera (el zip crea una carpeta dentro de otra) | Ejecutar desde la carpeta que tiene `compose.yaml` |
| 2026-12-07/08 | Los tres | `El Webhook devolvió HTTP 500` | Gemini saturado: «Service unavailable — high demand» | Volver a ejecutar; en la versión final, reintento automático del nodo |
| 2026-12-13 | Los tres | La consola mostraba `Programaci├│n` | Codificación de la consola de Windows | `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8` |
| 2026-12-13 | Los tres | Un cambio en `config_antes.json` no se aplicaba | El Bloc de notas no guardó; `Set-Content` de PowerShell 5.1 agrega BOM | Escribir el archivo con `[System.IO.File]::WriteAllText` |

### 2026-12-06 · Tarea 2: implementar el procesador Python

- **Fecha y participantes:** 2026-12-06 · Joaquin, Tamara y Valeria · asistente de IA.
- **Propósito de la sesión:** comparar `processor.py` con cada instrucción de la Tarea 2 y corregir lo que faltaba.
- **Cambios realizados y evidencia asociada:**

| Instrucción de la Tarea 2 | Estado antes | Cambio |
| --- | --- | --- |
| `processor.py` y README con cómo ejecutarlo | Cumplido | Tabla "Qué hace processor.py en cada caso" en el README |
| Nombre del archivo sin extensión como identificador | Cumplido | — |
| Enviar con `call_n8n` | Cumplido | — |
| Validar campos, **tipos**, valores, `id` y coherencia | Parcial: un tipo inesperado (por ejemplo `category` como lista) **hacía caer el programa** | `validar_respuesta()` revisa en 4 pasos: campos, tipos, valores y coherencia |
| Diccionario por identificador guardado como JSON; cargar si existe | Cumplido | Ahora también detecta registros que no son diccionarios |
| No reenviar `resolved`/`needs_review`; reintentar `error` | Cumplido | — |
| Inbox vacío: terminar sin enviar | Cumplido | Mensaje explícito y aviso si la carpeta no existe |
| **Consulta vacía: `error` sin enviarla** | **No cumplido**: la marcábamos `needs_review` | Ahora `error` sin llamar a n8n; se reintenta cuando se corrige el archivo |
| Conexión o respuesta inválida: `error` con motivo y conservar resultados | Cumplido | Probado que no se pierden los resultados anteriores |
| Estado corrupto: informar y no sobrescribir | Cumplido | — |
| `config.example.json` sin secretos | Cumplido | — |

- Otros cambios:
  - Un `.txt` que no está en UTF-8 **hacía caer el programa**; ahora queda en `error` sin enviarse.
  - `config.json` inválido o incompleto **hacía caer el programa** con un error técnico; ahora explica qué falta.
  - La pausa entre consultas se aplicaba aunque no se enviara nada; ahora solo antes de un envío real.
  - El tablero de otro archivo de estado (comparación antes/después) se guarda con otro nombre y no pisa al principal.

* **Decisiones y motivos:**
  - La consulta vacía pasó de `needs_review` a `error` porque lo exige la consigna.
  - Una respuesta con campos de más también es `error`, porque el contrato define exactamente seis propiedades.
* **Dificultades y cómo se investigaron:** los errores de tipos y de codificación se encontraron releyendo el código contra la consigna y escribiendo una prueba para cada caso antes de corregirlo.
* **Uso de IA o ayuda externa y cómo se verificó:** hicimos la comparación y las correcciones con ayuda de la IA. Se verificó con:
  - **36 pruebas automáticas** (antes 24), que pasan en Python 3.11 y 3.13;
  - una ejecución de punta a punta con n8n 2.46.5 y el Gemini simulado, con 19 consultas (las 15 del inbox más 4 casos límite), una segunda ejecución con el mismo inbox, la recuperación de la consulta vacía, n8n apagado, estado corrupto, inbox vacío y configuración incompleta (`docs/pruebas.md`, T13–T16).
* **Material generado que se corrigió o descartó y motivo:** se descartó la decisión del 2026-12-05 de tratar la consulta vacía como `needs_review`.
* **Próximos pasos y responsables:** cada integrante lee `processor.py` y explica `validar_respuesta()` y el bucle de `main()` a otro (los tres).

### 2026-12-06 · Tarea 3: workflow de n8n y prompt

- **Fecha y participantes:** 2026-12-06 · Joaquin, Tamara y Valeria · asistente de IA.
- **Propósito de la sesión:** revisar el workflow y el prompt contra la política de estados, y tener una forma rápida de probar una consulta sola.
- **Cambios realizados y evidencia asociada:**
  - Prompt: se agregó que una gestión humana ("se resuelve manualmente", "mediante atención humana") es `needs_review`; la regla de ausencia ahora menciona las preguntas a futuro; se aclara que categoría y fuentes no son lo mismo.
  - La consulta va entre `<consulta>` y la base entre `<base_de_conocimiento>`.
  - Nuevo `probar_consulta.py`: envía una consulta escrita a mano, muestra el JSON y lo valida con la misma función del procesador. Con `--prueba` usa la URL de prueba de n8n.
  - Explicación del workflow y copia del prompt en `docs/diseno.md`; pruebas T17–T23 en `docs/pruebas.md`.
  - Guía de instalación y pruebas con capturas de n8n 2.46.5.
- **Decisiones y motivos:** el `id` lo pone el nodo Code y no el modelo, para que nunca cambie; no se agregó rama de error en n8n porque `error` lo registra Python.
- **Dificultades y cómo se investigaron:** una prueba dio "0 coincidencias" por leer un archivo viejo del simulador; se cambió el simulador para guardar siempre el último pedido y se confirmó que el prompt nuevo llega a la API. `probar_consulta.py` enviaba consultas vacías; se corrigió.
- **Uso de IA o ayuda externa y cómo se verificó:** se ajusta el prompt; se verificó con 36 pruebas automáticas, 15/15 consultas.
- **Próximos pasos y responsables:** ejecutar las 15 consultas y los 2 casos nuevos con Gemini real y completar `docs/pruebas.md` (responsables: los tres).

### 2026-12-06 · Tarea 4: integrar y ejecutar el sistema

- **Fecha y participantes:** 2026-12-06 · Joaquin, Tamara y Valeria · asistente de IA.
- **Propósito de la sesión:** conectar `processor.py` con el workflow publicado y comprobar el recorrido completo, la persistencia y el reintento de errores.
- **Cambios realizados y evidencia asociada:**
  - Las consultas propias 013–015 pasaron a `casos_adicionales/`: la tarea pide la ejecución con las doce del starter.
  - `processor.py` ahora imprime `Solicitudes enviadas a n8n en esta ejecución: N`; nueva prueba automática (37 en total).
  - Cinco ejecuciones registradas en `docs/pruebas.md`, sección E, con evidencias en `docs/evidencias/integracion/`.
  - README: sección "Conectar y ejecutar el sistema completo (Tarea 4)".
- **Decisiones y motivos:** para comprobar que las solicitudes llegan a n8n no alcanza con lo que dice Python, así que se contaron las ejecuciones del workflow en n8n antes y después de cada corrida (12, 0, 1, 1, 1: coinciden con lo que informa Python).
- **Dificultades y cómo se investigaron:** al principio no había forma rápida de ver si una ejecución mandaba algo; de ahí la línea nueva del resumen.

### 2026-12-06 · Tarea 5: probar y mejorar la solución

- **Fecha y participantes:** 2026-12-06 · Joaquin, Tamara y Valeria · asistente de IA.
- **Propósito de la sesión:** completar el registro de casos, separar contrato de contenido y hacer una modificación justificada con comparación antes/después.
- **Cambios realizados y evidencia asociada:**
  - Cuatro casos propios nuevos (016 sin información, 017 varias preguntas, 018 gestión humana, 019 ambigua), con el esperado escrito a las 19:55, antes de ejecutarlos. Total: 7 casos propios.
  - **Modificación:** control de fundamentación en `processor.py` (`datos_sin_respaldo()`), alerta en terminal, tablero y `probar_consulta.py`; 5 pruebas nuevas (42).
  - `comparar.py` calculaba el porcentaje sobre todos los esperados (19) en vez de las consultas comparadas (12); corregido.
  - Registro completo en `docs/pruebas.md`, sección F; evidencias en `docs/evidencias/mejora/`.
- **Decisiones y motivos:** se eligió un cambio en el código y no en el prompt porque con el simulador no se puede medir si un cambio de prompt mejora las decisiones de Gemini; el control de fundamentación sí se puede comprobar con evidencia. La alerta no cambia el estado para no inventar derivaciones por falsos positivos.
- **Dificultades y cómo se investigaron:** 017 y 019 no se pueden evaluar con el simulador (no tiene respuesta para ellos): quedan pendientes con Gemini real. Se detectó que una respuesta que siempre incumple el contrato se reintenta en cada ejecución.
- **Material generado que se corrigió o descartó y motivo:** se descartó que la alerta cambiara el estado a `needs_review`.

### 2026-12-06 · Tarea 6: consolidar la entrega

- **Fecha y participantes:** 2026-12-06 · Joaquin, Tamara y Valeria · asistente de IA.
- **Propósito de la sesión:** dejar la entrega reproducible, sin secretos, y preparar la defensa.
- **Cambios realizados y evidencia asociada:**
  - README reorganizado con integrantes, funcionamiento, configuración, comandos, cómo reproducir las pruebas, limitaciones y enlaces.
  - Nuevo `revisar_entrega.py`: archivos obligatorios, secretos, credenciales en `workflow.json` y correos reales. Se probó con una copia "sembrada" con 4 problemas a propósito: detectó los 4.
  - **Reproducción desde un clon limpio:** se creó un repositorio git temporal, se clonó, se importó el `workflow.json` del clon en una instancia de n8n nueva, se publicó y se siguió el README: 42 pruebas OK, revisión sin problemas, 12 consultas (8 `resolved`, 4 `needs_review`) y 0 envíos en la segunda ejecución. Después de ejecutar, `git status` quedó limpio: `config.json`, el estado y el tablero no se suben (`docs/evidencias/entrega/copia_limpia.txt`).
  - Presentación incluida en `presentacion/` (PDF y PPTX) y enlazada desde `presentacion/README.md`.
  - La demo usaba `consulta_016` y `017`, que chocaban con los casos propios; ahora usa 020 y 021.
  - Resumen de contribuciones, decisiones y uso de IA al principio de esta bitácora.
- **Decisiones y motivos:** `revisar_entrega.py` acepta `config.json` y el estado si `.gitignore` los excluye, porque es la situación normal de una carpeta de trabajo.
- **Dificultades y cómo se investigaron:** la reproducción se hizo en el puerto 5680 porque el 5678 lo usaba otra instancia de prueba; es el único cambio respecto del README.
- **Uso de IA o ayuda externa y cómo se verificó:** hicimos la revisión y la reproducción con ayuda de la IA.
- **Material generado que se corrigió o descartó y motivo:** nada en esta sesión.
- **Próximos pasos y responsables:** completar integrantes, contribuciones y enlace del repositorio; subir el repositorio y entregar el enlace antes de la fecha límite; ensayar la defensa (responsables: los tres).

### 2026-12-06 (22:30) · Revisión general y correcciones

- **Fecha y participantes:** 2026-12-06 · Joaquin, Tamara y Valeria · asistente de IA como apoyo.
- **Propósito de la sesión:** revisar todo el proyecto antes de entregarlo y corregir lo que no cumplía la consigna.
- **Qué encontramos:**
  - La temperatura de Gemini estaba en 0.2 y la guía oficial recomienda dejarla en 1.0.
  - El control de números daba avisos falsos (por ejemplo, "4" contra "cuatro" en la base).
  - En Windows, algunos símbolos cortaban el programa y las consultas creadas con PowerShell no se leían.
  - Algunos documentos tenían datos viejos.
- **Cambios realizados y evidencia asociada:** corregimos el workflow (sin temperatura), el procesador (control de números y lectura de archivos de Windows) y los documentos, y agregamos 5 pruebas automáticas (47 en total). Detalle en `docs/pruebas.md`, sección G.
- **Uso de IA o ayuda externa y cómo se verificó:** hicimos la revisión con ayuda de la IA; cada corrección se comprobó con las pruebas automáticas y en n8n.
- **Material generado que se corrigió o descartó y motivo:** la temperatura 0.2 y la primera versión del control de números.
- **Próximos pasos y responsables:** probar todo con Docker y Gemini real (los tres).

### 2026-12-07 (noche) a 2026-12-08 (00:18) · Instalación en la computadora de Tamara con Docker y Gemini real

- **Fecha y participantes:** 2026-12-07/08 · Joaquin, Tamara y Valeria · asistente de IA (guía paso a paso).
- **Propósito de la sesión:** instalar el proyecto en Windows con Docker Desktop, crear la credencial propia de Gemini y correr por primera vez las 12 consultas con Gemini real.
- **Cambios realizados y evidencia asociada:** ningún cambio de código. 47 pruebas automáticas OK; workflow importado y publicado; 12 consultas procesadas con Gemini real. Estado guardado: `docs/evidencias/gemini_real_v1.json` (08/12, 00:18).
- **Dificultades y cómo se resolvieron:**
  - `docker compose` respondía *no configuration file provided*: la terminal estaba en la carpeta de afuera (el zip crea una carpeta dentro de otra). Se resolvió entrando a la carpeta que tiene `compose.yaml`.
  - `probar_consulta.py` sin texto mostraba el modo de uso: hay que pasarle la pregunta entre comillas.
  - Una consulta dio *El Webhook devolvió HTTP 500*; al volver a ejecutar funcionó. Más adelante (13/12) se vio en n8n que la causa era Gemini saturado.
- **Duración aproximada:** unas 4 horas.
- **Próximos pasos:** clase de consulta del 13/12.

### 2026-12-13 (tarde) · Clase de consulta: devoluciones de los profesores

- **Fecha y participantes:** 2026-12-13 · Joaquin, Tamara y Valeria.
- **Qué nos sugirieron los profesores:**
  - Bitácora con tiempos; medir el cuello de botella y los tiempos de respuesta, modificar y mostrar que demora menos.
  - Prompt de n8n menos específico: que se pueda cambiar la base y las preguntas y funcione igual.
  - Flujo de n8n no lineal, que lea por bloque y no de a una; un id por pregunta; que lea del archivo y lo guarde.
  - Que los 3 usen su propia credencial; no subir la API key a GitHub; subir el repositorio y mandar el link.
  - Bitácora en PDF; video de que corre bien; explicar cómo lo hicimos, qué fallas surgieron y cómo las solucionamos.
- **Decisión:** Todos los cambios de la versión 2 salen de estas sugerencias. Primero medir la versión 1 sin tocarla, después cambiar el flujo y el prompt, y medir de nuevo con las mismas pruebas.

### 2026-12-13 (16:20 a 18:54) · Línea de base: medición de la versión 1 con Gemini real

- **Fecha y participantes:** 2026-12-13 · Joaquin, Tamara y Valeria · asistente de IA (guía de los comandos).
- **Propósito de la sesión:** medir el tiempo de respuesta y encontrar el cuello de botella antes de cambiar nada.
- **Cambios realizados y evidencia asociada:**
  - 16:25 Respaldo completo de la carpeta (`C:\proyectos\respaldo_v1_13dic`).
  - `config_antes.json` con un estado aparte (`data/state_antes.json`) para no tocar la memoria real.
  - 3 corridas de las 12 consultas (16:39, 16:46, 16:51): **81,2 / 79,5 / 76,3 s**, promedio **79,0 s**, 4 errores en 36.
  - Executions y Logs de n8n: pausa fija 58 %, n8n 41 % (Gemini = 95 % de cada ejecución), Python 2 %.
  - Calidad con `comparar.py` (noche del 8/12 contra la corrida 3): 11/12 estados iguales (la 011 fue error técnico).
  - 6 preguntas nuevas (030–035), con el esperado escrito antes; 3 corridas (18:37, 18:45, 18:47): **40,9 / 34,7 / 35,6 s**, promedio **37,1 s**, 0 errores, 18/18 como se esperaba.
  - Evidencias: `docs/evidencias/medicion_antes/` (salidas, estados, `tiempos.csv`, `tiempos_extra.csv`, `calidad.md`).
- **Dificultades y cómo se resolvieron:**
  - El Bloc de notas no guardó el cambio de `config_antes.json`. Se cambió con PowerShell usando `[System.IO.File]::WriteAllText`, porque `Set-Content` de PowerShell 5.1 agrega una marca BOM y el JSON no se leía.
  - La consola mostraba `Programaci├│n`: faltaba `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8`. Afectó solo lo que se ve en pantalla (la salida guardada de la corrida 1); los datos del estado estaban bien.
  - Errores *HTTP 500*: en n8n, el nodo Consultar Gemini decía *Service unavailable — high demand*, y n8n sugería activar el reintento automático del nodo. Caían en consultas distintas cada vez.
  - Se corrió dos veces la medición de la corrida 1 de las preguntas nuevas y una línea del CSV quedó con una "N": se verificó que el resultado válido era el mostrado y se corrigió la línea.
- **Decisiones y motivos:** atacar la pausa fija y los errores de Gemini; no optimizar la lectura de la base (21 ms).
- **Duración aproximada:** 2 h 30 min.

### 2026-12-13 (noche) · Versión 2: por bloques, no lineal y genérica

- **Fecha y participantes:** 2026-12-13 · Joaquin, Tamara y Valeria · asistente de IA como apoyo (criterios del equipo: código simple, que se pueda explicar, y la versión 1 guardada aparte).
- **Propósito de la sesión:** construir los cambios que nos sugirieron los profesores en la clase de consulta y probarlos antes de instalarlos.
- **Cambios realizados:**
  - Python manda **bloques de 6 consultas** en un pedido (`processor_v2.py`), sin pausa fija, y mide los tiempos.
  - Workflow nuevo: Webhook → Leer base (una vez) → Separar consultas → **bucle** (Recorrer consultas) → Consultar Gemini con **reintento automático** (3 intentos, 4 s) y **salida de error** → Armar respuesta / Armar fallo → vuelve al bucle → Juntar resultados → Responder.
  - Prompt **genérico**: sin nombre de institución; categorías y fuentes llegan desde Python. Python lee las fuentes de la base. El tablero toma el título de la base.
  - Base de otra institución para probar: `knowledge/biblioteca_las_acacias.md` y `pruebas_otra_base/`.
- **Cómo se verificó:** n8n 2.46.5 + Gemini simulado: 12 consultas en 2 pedidos; Gemini falla 2 veces → el reintento resuelve; falla siempre → solo esa consulta en `error`; biblioteca sin tocar código; un bloque de más de 60 s → n8n lo corta y las 6 quedan en `error` (se reintentan después); 71 pruebas automáticas.
- **Material corregido:** las notas del lienzo tapaban la línea del bucle y un nodo: se reubicaron.

### 2026-12-14 (10:35 a 11:54) · Instalación de la versión 2 y medición "después" con Gemini real

- **Fecha y participantes:** 2026-12-14 · Joaquin, Tamara y Valeria · asistente de IA (guía).
- **Cambios realizados y evidencia asociada:**
  - 10:35 Archivos copiados; 71 pruebas OK. 10:46 Workflow importado; la credencial quedó elegida sola; publicado.
  - 10:55 **Otra institución** (biblioteca): 6/6 como se esperaba, 1 pedido, 34,9 s. En Logs, una llamada a Gemini tardó 22,81 s y las otras cinco entre 1,32 y 2,80 s.
  - 12 consultas, 3 corridas (11:29, 11:35, 11:39): **68,9 / 39,0 / 17,4 s**, promedio **41,8 s (−47 %)**, 2 pedidos por corrida, 0 errores, 12/12 como se esperaba.
  - Calidad (corrida 3 de cada versión): 11/12 → **12/12**; la 002 pasó de calendario a horarios; el prompt genérico no empeoró las respuestas.
  - 6 preguntas nuevas (11:48, 11:50, 11:52): **40,6 / 30,0 / 13,9 s**, promedio **28,2 s (−24 %)**, 1 pedido, 0 errores, 18/18.
  - Evidencias: `docs/evidencias/medicion_despues/` y `docs/evidencias/otra_base/`.
- **Dificultades y cómo se investigaron:** Gemini estuvo más lento y variable en cada llamada.
- **Decisiones y motivos:** se mantienen los bloques de 6 (el bloque más lento tardó 38,4 s, debajo del límite de 60 s).
- **Lo que observamos:** al cambiar el workflow de n8n la mejora se notó enseguida. Las 12 consultas pasaron de 79,0 s a 41,8 s de promedio (−47 %) y la mejor corrida bajó de 76,3 s a 17,4 s. En Executions se ve la diferencia: antes había una ejecución por consulta y ahora una por bloque de 6 (2 en lugar de 12). Los errores desaparecieron (de 4 a 0), porque el nodo de Gemini reintenta solo cuando está saturado, y las respuestas no empeoraron con el prompt genérico (12/12 con el estado esperado). Lo que no depende de nosotros es lo que tarda cada llamada a Gemini, que sigue variando.
- **Duración aproximada:** 1 h 20 min.

### 2026-12-14 (13:09 a 13:46) · Unificación en una sola versión y orden de las evidencias

- **Fecha y participantes:** 2026-12-14 · Joaquin, Tamara y Valeria · asistente de IA.
- **Propósito de la sesión:** en la carpeta convivían la versión 1 y la 2, y surgió la duda de si funcionaría si los profesores cambian la base.
- **Cambios realizados y evidencia asociada:**
  - Una sola versión: `processor.py` (por bloques), `workflow.json` ("Consultas por bloques", `/webhook/consultas-bloques`), `config.example.json`, `tests/test_processor.py` (48 pruebas). Se borraron los archivos `_v2`.
  - Bases de **cualquier formato**: con `ID:`, solo con títulos (el título se convierte en identificador) o sin títulos (una sola fuente, `documento`). Si no hay `categories` en la configuración, se usan las secciones de la base.
  - Las notas del lienzo de n8n quedaron con los textos escritos por el equipo.
  - Respaldo previo: `respaldo_v1_y_v2_14dic`. El flujo de la versión 1 sigue guardado en n8n; el de la versión 2 se despublicó.
  - Evidencias ordenadas en `medicion_antes/`, `medicion_despues/` y `otra_base/`; se compararon con `fc.exe /b` y se borraron 5 copias idénticas.
- **Cómo se verificó:** entorno de prueba (pruebas U1–U12 de `docs/pruebas.md`, sección I, con bases de un gimnasio y una farmacia inventadas) y en la computadora de Tamara con Gemini real: 48 pruebas OK y `probar_consulta.py` → cumple el contrato.
- **Duración aproximada:** 40 min.
- **Próximos pasos:** actualizar README, diseño y pruebas; presentación final y guion; video; subir a GitHub (responsables: los tres).

### 2026-12-14 (tarde y noche) · Documentación, exposición y entrega

- **Fecha y participantes:** 2026-12-14 · Joaquin, Tamara y Valeria · asistente de IA como apoyo.
- **Propósito de la sesión:** dejar la documentación coherente con la versión final y preparar la exposición y la entrega.
- **Cambios realizados y evidencia asociada:**
  - README, `docs/diseno.md` y `docs/pruebas.md` actualizados a la versión final (secciones H e I de pruebas con las mediciones y la unificación).
  - Mediciones ordenadas en `docs/evidencias/medicion_antes/`, `docs/evidencias/medicion_despues/` y `docs/evidencias/otra_base/`.
  - Presentación final de 8 diapositivas y guion: Joaquin (versión 1 y problemas), Tamara (medición y cambios), Valeria (resultados, aprendizajes y límites).
  - Bitácora revisada y completada (integrantes, contribuciones, forma de trabajo y verificación del entorno) y exportada en PDF.
- **Decisiones y motivos:** la exposición se centra en los errores, la medición y las mejoras, porque los profesores ya conocen la estructura del proyecto.
- **Dificultades y cómo se investigaron:** nada nuevo en esta sesión.
- **Material generado que se corrigió o descartó y motivo:** se quitó de la exposición el tablero y la prueba con otra institución, para no extender el tiempo; quedan documentados en `docs/pruebas.md`.
- **Próximos pasos y responsables:** subir el repositorio a GitHub sin `config.json` ni claves y mandar el link junto con la bitácora en PDF; grabar el video del sistema funcionando; ensayar la defensa (los tres).
