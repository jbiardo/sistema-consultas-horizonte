# Sistema inteligente de gestión de consultas — Centro Horizonte

## Equipo

| Integrante | Rol principal en el proyecto |
|---|---|
| Joaquin Biardo | (completar) |
| Tamara Rodriguez | (completar) |
| Valeria Sinibaldi | (completar) |

**Repositorio:** <https://github.com/jbiardo/sistema-consultas-horizonte> · Contribuciones y registro de trabajo: [`docs/bitacora.md`](docs/bitacora.md)
(versión PDF: [`docs/bitacora.pdf`](docs/bitacora.pdf)).

Prototipo que lee consultas desde archivos de texto, usa la documentación de una institución para **responderlas con
evidencia** o **derivarlas a revisión humana**, y conserva los resultados entre ejecuciones. Integra **Python**, **n8n**
(en Docker) y **Gemini**. Viene con la base del Centro Horizonte (ficticio), pero funciona con la base de **cualquier
institución** sin tocar el código.

> *Python recuerda, n8n conecta, Gemini decide.*

## Versión final: qué cambió y por qué

Después de la clase de consulta del 13/12 medimos dónde se iba el tiempo y rehicimos el flujo. Resumen (detalle en
[`docs/diseno.md`](docs/diseno.md) y números en [`docs/pruebas.md`](docs/pruebas.md), sección H):

| | Versión 1 (hasta el 13/12) | Versión final (14/12) |
|---|---|---|
| Envío a n8n | Una consulta por pedido, con 4 s de pausa fija entre pedidos | **Bloques** de hasta 6 consultas por pedido, sin pausa fija |
| Flujo de n8n | Lineal, 6 nodos | **No lineal:** bucle que procesa de a una, con rama de error |
| Si Gemini está saturado | La consulta quedaba en `error` hasta la próxima ejecución | El nodo de Gemini **reintenta hasta 3 veces**; si igual falla, solo esa consulta queda en `error` |
| Prompt | Con el nombre del Centro y las listas de categorías y fuentes escritas | **Genérico:** las categorías y las fuentes llegan desde Python |
| Base de conocimiento | Solo la del Centro Horizonte | **Cualquiera** que esté en `knowledge/` (con o sin `ID:`, con o sin títulos) |
| 12 consultas (promedio de 3 corridas, Gemini real) | 79,0 s, 12 pedidos, 4 errores en 36 | **41,8 s (−47 %)**, 2 pedidos, 0 errores en 36 |

## Cómo funciona

```
inbox/*.txt ──▶ processor.py ──1 pedido por bloque──▶ n8n (Docker) ──una por una──▶ Gemini
                     ▲                                │ lee knowledge/<base>.md (solo lectura)
                     └──── un resultado por consulta ─┘
       valida el contrato ─▶ data/state.json ─▶ data/tablero.html  (+ data/tiempos.csv)
```

1. `processor.py` lee la base de conocimiento y saca de ahí las **fuentes válidas** (las secciones). Las categorías salen
   de `config.json`; si no están, se usan las mismas secciones. `fuera_de_alcance` existe siempre.
2. Lee cada `inbox/*.txt` (el nombre sin `.txt` es el **id**). Omite las que ya están `resolved` o `needs_review` en
   `data/state.json`. Las vacías o ilegibles quedan en `error` sin enviarse.
3. Agrupa las pendientes en bloques (`block_size`, 6 por defecto) y manda **un pedido por bloque** con `call_n8n`:
   `{archivo_base, categorias, fuentes, consultas: [{id, question}, ...]}`.
4. En n8n el workflow lee la base **una vez por bloque**, separa las consultas y un **bucle** las pasa de a una por
   Gemini. Cada una vuelve con los 6 campos del contrato (`id`, `category`, `status`, `answer`, `reason`, `sources`); si
   Gemini falla después de 3 intentos, vuelve un aviso `fallo` para esa consulta y el bucle sigue.
5. Python busca cada resultado **por id**, valida el contrato y guarda. Un aviso `fallo`, un resultado que falta o uno
   fuera de contrato quedan en `error` y se reintentan en la próxima ejecución.
6. En las respuestas `resolved` controla que los números, horas y correos aparezcan en las secciones citadas
   (**control de fundamentación**): si no, deja un AVISO, sin cambiar el estado.
7. Guarda todo en `data/state.json`, genera el **tablero de revisión** `data/tablero.html` y agrega una línea con el
   tiempo de la corrida a `data/tiempos.csv`.

![Workflow en n8n](docs/evidencias/workflow.png)

## Archivos del equipo

| Archivo | Qué es |
|---|---|
| `processor.py` | Procesador: lectura, envío por bloques, validación del contrato, estado, errores, control de fundamentación y tiempos |
| `workflow.json` | Workflow de n8n "Consultas por bloques" para importar (sin credenciales) |
| `tablero.py` | **Funcionalidad distintiva:** tablero HTML con semáforo, filtros y el texto de cada fuente citada. También lee las secciones de la base |
| `probar_consulta.py` | Envía **una** consulta escrita a mano y dice si la respuesta cumple el contrato |
| `comparar.py` | Compara dos ejecuciones (antes/después) contra los resultados esperados |
| `verificar_entorno.py` | Comprueba el entorno (Python, Docker, n8n 2.46.5, base montada en solo lectura) en un comando |
| `revisar_entrega.py` | Revisa la entrega: archivos obligatorios, sin secretos, credenciales ni correos reales |
| `tests/test_processor.py` | 48 pruebas automáticas (sin red ni Docker) |
| `config.example.json` | Configuración de ejemplo para la base del Centro Horizonte |
| `config_pruebas_extra.example.json` | Configuración para las 6 preguntas nuevas de `pruebas_extra/` |
| `config_otra_base.example.json` | Configuración para la base de otra institución (`knowledge/biblioteca_las_acacias.md`) |
| `pruebas_extra/` | 6 preguntas nuevas (030 a 035) que se usaron para medir el antes y el después |
| `pruebas_otra_base/` | 6 preguntas para la biblioteca ficticia |
| `casos_adicionales/` | 7 consultas propias (013 a 019) con casos límite; quedan fuera del inbox |
| `docs/` | Diseño, bitácora (también en PDF), pruebas y evidencias de cada medición |
| `presentacion/` | Presentación final y guion de la exposición |

Los archivos del starter (`compose.yaml`, `http_client.py`, `knowledge/knowledge_base.md`, `inbox/consulta_001..012.txt`,
guías y plantillas) se usan sin cambios.

## Puesta en marcha

Requisitos: Docker con Compose v2, Python 3.11 o posterior y una clave **propia** de Gemini
([guía de inicio](guia_de_inicio.md)). En Windows usar `python`; en Linux/macOS, `python3`.
Todos los comandos se ejecutan **desde la carpeta del proyecto**. Cada integrante usa su propia clave en su propio n8n.

### 1. Iniciar n8n y cargar la credencial

```text
docker compose up -d --wait
python verificar_entorno.py
```

Abrir http://localhost:5678 y crear la cuenta local de n8n. En **Credentials → Create credential → Google Gemini(PaLM)
Api**, pegar la clave de [Google AI Studio](https://aistudio.google.com/apikey) y guardar: tiene que aparecer el aviso
verde. La clave queda solo dentro de n8n: no va en ningún archivo del proyecto, ni en capturas, ni en GitHub.

### 2. Importar y publicar el workflow

1. En n8n: **Create workflow → ⋯ → Import from File →** `workflow.json`.
2. En el nodo **Consultar Gemini**, revisar que esté elegida la credencial y que el modelo sea `models/gemini-3.5-flash-lite`.
3. Guardar y **Publish**. Tiene que llamarse **"Consultas por bloques"** y escuchar en
   `http://127.0.0.1:5678/webhook/consultas-bloques`.

### 3. Probar una consulta

```text
copy config.example.json config.json        (Windows; en Linux/macOS: cp)
python probar_consulta.py "¿Programación Inicial tiene costo?"
```

Muestra el JSON que devolvió n8n y termina con **"Cumple el contrato."** o con la lista de problemas.

### 4. Procesar el inbox

```text
python processor.py
```

Salida (resumida) de la corrida 3 de la medición, con Gemini real:

```text
Consultas en inbox: 12   Estado: data/state.json   Base: knowledge_base.md
Fuentes leídas de la base: calendario, certificaciones, cursos, inscripciones, institucion

Bloque 1 de 2: 6 consultas en 9.2 s
  [resolved    ] consulta_001: (respuesta de Gemini)
  ...
Bloque 2 de 2: 6 consultas en 7.8 s
  ...
  [needs_review] consulta_012: (motivo de la derivación)

Resumen: {'resolved': 8, 'needs_review': 4, 'error': 0, 'omitidas': 0}
Solicitudes enviadas a n8n en esta ejecución: 2 (12 consultas en bloques de hasta 6)
Tiempo total: 17.1 s
```

En n8n → **Executions** aparece **una ejecución por bloque** (2 para las 12 consultas). Si se vuelve a ejecutar,
las 12 salen como `[omitida]` y no se manda nada. Abrir `data/tablero.html` en el navegador para revisar cada respuesta
con el texto de su fuente.

### Usar la base de otra institución

1. Copiar la base (Markdown o texto) en la carpeta `knowledge/`. n8n solo puede leer esa carpeta.
2. Poner las consultas en una carpeta (por ejemplo `pruebas_otra_base/`).
3. Crear una configuración con `knowledge_file`, `inbox_dir`, un `state_file` propio y, si se quiere, `categories`.
   Ejemplo listo: `config_otra_base.example.json`.

```text
copy config_otra_base.example.json config_otra_base.json
python processor.py config_otra_base.json
```

No hay que tocar el código ni el workflow. La base puede tener distintos formatos:

| La base tiene… | Fuentes que se usan |
|---|---|
| Secciones `## ...` con una línea `` ID: `x` `` | `x` (como la base del Centro) |
| Solo títulos `## ...` | El título pasado a identificador: `## Horarios de atención` → `horarios_de_atencion` |
| Ningún título | Todo el documento es una sola fuente: `documento` |

### Detener

```text
docker compose stop
```

No usar `docker compose down -v`: borra el volumen con la cuenta, la credencial y el workflow.

## Configuración (`config.json`)

No tiene secretos. Se crea copiando `config.example.json`.

| Opción | Uso |
|---|---|
| `webhook_url` | URL de producción del workflow publicado (`/webhook/consultas-bloques`) |
| `inbox_dir` | Carpeta de consultas |
| `state_file` | Archivo de estado. Con otro nombre se puede repetir todo sin perder lo anterior; el tablero se guarda como `tablero_<nombre>.html` |
| `knowledge_file` | Base de conocimiento; tiene que estar en `knowledge/` |
| `categories` | Categorías permitidas (opcional; si no está, se usan las secciones de la base). `fuera_de_alcance` se agrega siempre |
| `block_size` | Consultas por pedido a n8n (6 por defecto) |
| `pause_seconds` | Pausa entre **bloques** (0 por defecto; los reintentos los hace n8n) |

## Qué hace `processor.py` en cada caso

| Caso | Qué hace | Se envía a n8n |
|---|---|---|
| Consulta nueva o que estaba en `error` | Va en el próximo bloque; se valida y se guarda | Sí |
| Consulta ya `resolved` o `needs_review` | La omite | No |
| Inbox vacío | Termina sin enviar nada | No |
| Archivo vacío o en una codificación que no es UTF-8 ni UTF-16 | `error` con el motivo; se reintenta cuando se corrija | No |
| Gemini falla 3 veces seguidas con una consulta | Solo esa queda en `error`; el resto del bloque se guarda | Sí |
| n8n caído, HTTP 500/404 o JSON inválido | Todo el bloque en `error`; se conservan los resultados anteriores | Sí (falla) |
| Resultado que no cumple el contrato o que falta | `error` con el problema exacto | Sí |
| `resolved` con un dato que no está en sus fuentes | Se guarda igual y deja un **AVISO** | Sí |
| `state.json` corrupto | Muestra el problema, termina con código 1 y no modifica el archivo | No |
| Configuración incompleta, base inexistente o fuera de `knowledge/` | Explica qué falta y termina con código 1 | No |

## Cómo reproducir las pruebas

| Qué | Comando | Qué se tiene que ver |
|---|---|---|
| Pruebas automáticas (sin red) | `python -m unittest discover -s tests -v` | 48 pruebas, `OK` |
| Una consulta suelta | `python probar_consulta.py "texto"` | JSON + "Cumple el contrato." |
| Las 12 del starter | `python processor.py` (y otra vez) | 2 pedidos; después 0 |
| Las 6 preguntas nuevas | copiar `config_pruebas_extra.example.json` como `config_pruebas_extra.json` y `python processor.py config_pruebas_extra.json` | 1 pedido; 3 `resolved` y 3 `needs_review` |
| Otra institución | `python processor.py config_otra_base.json` | 1 pedido; 3 `resolved` y 3 `needs_review` |
| Medir el tiempo de una corrida | `Measure-Command { python processor.py config_x.json \| Out-Host }` (PowerShell) | segundos totales; también queda en `data/tiempos.csv` |
| Comparar dos corridas | `python comparar.py <estado_antes> <estado_despues> docs/evidencias/esperados.json` | tabla y coincidencias |

Para medir otra vez desde cero sin perder resultados, usar una configuración con otro `state_file`. Las mediciones
del antes y el después están en `docs/evidencias/medicion_antes/` y `docs/evidencias/medicion_despues/`.

## Limitaciones conocidas

- **La velocidad de Gemini no depende de nosotros:** cada llamada tardó entre 1,2 y 22,8 s según el momento. La versión
  final elimina las esperas fijas y los pedidos de más, pero no acelera a Gemini.
- **Un bloque no puede pasar de 60 s en n8n** (límite configurado en el contenedor): si Gemini está muy lento, n8n corta
  la ejecución, todo el bloque queda en `error` y se reintenta en la próxima ejecución. Con Gemini lento conviene bajar
  `block_size`.
- **Gemini puede equivocarse:** por eso existen `needs_review`, el control de fundamentación y el tablero.
- **Control de fundamentación parcial:** controla números, horas y correos, no el resto del texto.
- **Inyección de instrucciones:** la consulta va delimitada y se trata como dato, pero no es una protección perfecta.
- **Con una base sin títulos** todo es una sola fuente, así que el tablero no puede mostrar la parte exacta que respalda
  cada respuesta.

## Antes de entregar

```text
python revisar_entrega.py
```

Termina con "Entrega revisada: sin problemas." No subir nunca `config.json` con datos personales, credenciales
exportadas ni copias del volumen de n8n.

## Documentación

- [Diseño](docs/diseno.md) · [Bitácora](docs/bitacora.md) ([PDF](docs/bitacora.pdf)) · [Pruebas](docs/pruebas.md)
- [Presentación](presentacion/presentacion.pdf) · [Guion de la exposición](presentacion/README.md)
- [Guía de instalación y pruebas (PDF, versión 1)](docs/Guia_instalacion_y_pruebas.pdf): la instalación de Docker, n8n
  y la credencial sigue igual; el workflow y la URL cambiaron (pasos 2 y 3 de arriba).
- Material del starter: [especificación técnica](especificacion_tecnica.md) · [criterios de evaluación](criterios_evaluacion.md) · [guía de inicio](guia_de_inicio.md)
