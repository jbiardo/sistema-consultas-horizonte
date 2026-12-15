# Presentación y guion de la exposición

**Presentación:** [`presentacion.pdf`](presentacion.pdf) (editable: [`presentacion.pptx`](presentacion.pptx)).
Cada diapositiva tiene en las notas del orador lo que dice cada integrante.

Duración: **10 minutos con las preguntas** → unos 7:20 de oral (con los recortes opcionales; unos 8:10 completo) y el resto
para preguntas. La exposición no repite la estructura del proyecto: se centra en los **problemas** que aparecieron, lo que
**medimos**, lo que **cambiamos** después de la clase de consulta y **cuánto mejoró**.

| Diapositiva | Quién | Idea principal |
|---|---|---|
| 1. Portada | Joaquin | Qué vamos a contar |
| 2. La versión 1: cómo empezamos | Joaquin | Flujo lineal de n8n: una consulta por pedido, pausa fija; los tres estados |
| 3. Problemas que aparecieron | Joaquin | Errores del entorno y el importante: Gemini saturado (HTTP 500) |
| 4. Medimos antes de cambiar | Tamara | Sugerencias de los profesores; 79,0 s; la pausa fija era el 58 %; Gemini, el 95 % |
| 5. Qué cambiamos | Tamara | Bloques de 6, bucle, reintento ×3, rama de error |
| 6. Prompt genérico | Tamara | Categorías y fuentes desde Python; bases de cualquier formato |
| 7. Resultados con Gemini real | Valeria | 79,0 → 41,8 s (−47 %), 12 → 2 pedidos, 4 → 0 errores, 12/12 |
| 8. Lo que aprendimos, los límites y cómo lo verificamos | Valeria | Medir antes de cambiar; lo que no depende de nosotros; 48 pruebas |

Tiempos aproximados: Joaquin 2:10 a 3:00 · Tamara 2:50 · Valeria 2:20.

## Guion

### Joaquin

#### Diapositiva 1 · Portada

«Buenas, somos Joaquin, Tamara y Valeria. Como la estructura del proyecto ya la conocen, vamos a contar cómo era la primera versión, qué problemas tuvimos, qué medimos, qué cambiamos después de la clase de consulta y cuánto mejoró.»

#### Diapositiva 2 · La versión 1: cómo empezamos

«Este es el flujo de n8n de la versión 1. Python lee cada consulta de la carpeta inbox y se la manda a n8n por el Webhook. n8n lee la documentación de la institución, la convierte en texto y le pregunta a Gemini. Gemini decide si la puede responder con la documentación o si hay que derivarla a una persona, y n8n le devuelve la respuesta a Python, que la guarda en el estado para no volver a mandarla.

Este flujo es lineal: va de a una consulta. Para 12 consultas hacía 12 pedidos y 12 ejecuciones en n8n, y entre una y otra Python esperaba 4 segundos fijos.

Cada consulta termina en uno de tres estados: resolved, si se responde con la documentación; needs_review, si la tiene que ver una persona; y error, si hubo un fallo técnico, que lo registra Python y se reintenta en la próxima ejecución.»

#### Diapositiva 3 · Problemas que aparecieron

*(Opcional, se puede recortar)* «Al instalarlo aparecieron problemas del entorno. Docker decía *no configuration file provided* porque estábamos en la carpeta de afuera. La consola de Windows mostraba mal los acentos. Y un cambio en la configuración no se aplicaba, porque PowerShell agregaba una marca invisible al principio del archivo.»

«El problema más importante fue otro. Algunas consultas daban error HTTP 500, y cada vez en una consulta distinta. Abrimos la ejecución en rojo en n8n y el nodo de Gemini decía *Service unavailable, high demand*: Gemini estaba saturado. No era un error de nuestro código, y el mismo n8n sugería activar el reintento automático del nodo. Eso lo terminamos usando en la versión final.»

*(Opcional, se puede acortar)* «También vimos que Gemini devuelve el JSON como texto, por eso hay un nodo que lo convierte. Y al final teníamos la versión 1 y la 2 mezcladas en la carpeta, así que dejamos una sola.»

«Tamara les cuenta cómo medimos.»

### Tamara

#### Diapositiva 4 · Medimos antes de cambiar

«En la clase de consulta, los profesores nos sugirieron medir el cuello de botella y los tiempos, que el flujo de n8n no fuera lineal y leyera por bloque, y que el prompt fuera genérico para poder cambiar la base y las preguntas.

Antes de cambiar nada, medimos la versión 1. La corrimos tres veces con las 12 consultas usando Measure-Command: el promedio fue 79 segundos, con 4 errores en total.

Después miramos en n8n, en Executions y en Logs, dónde se iba el tiempo. Lo que más pesaba era la pausa fija de 4 segundos entre consulta y consulta: 44 de 76 segundos, el 58 %. Dentro de n8n, el 95 % era esperar a Gemini. Leer la documentación tardaba 21 milisegundos, así que eso no valía la pena tocarlo.»

#### Diapositiva 5 · Qué cambiamos

«Con eso cambiamos el flujo. Este es el de la versión final, y tiene cuatro cambios.

Uno: Python ya no manda las consultas de a una; manda un bloque de 6 en un solo pedido, y n8n lee la documentación una sola vez por bloque.

Dos: el flujo dejó de ser lineal. Hay un bucle que le pasa a Gemini una consulta por vez, así una que falla no arrastra a las demás.

Tres: sacamos la pausa fija y activamos el reintento del nodo de Gemini, que lo vuelve a intentar hasta 3 veces si está saturado.

Cuatro: si igual falla, va por la rama de error, avisa esa consulta y el bucle sigue. El estado error lo sigue poniendo Python.»

#### Diapositiva 6 · Prompt genérico

«Lo otro que nos sugirieron fue un prompt menos específico. Antes decía "del Centro Horizonte" y tenía las categorías y las fuentes escritas a mano. Ahora habla de "una institución", y las categorías y las fuentes las manda Python en cada pedido, sacándolas de la propia base.

Para cambiar de institución se pone la base en la carpeta knowledge y se cambia una línea de la configuración. Funciona aunque la base tenga otro formato: con identificadores, solo con títulos o sin títulos.

Valeria cuenta los resultados.»

### Valeria

#### Diapositiva 7 · Resultados con Gemini real

«Medimos la versión final igual que la 1: las mismas 12 consultas, tres corridas, con Gemini real. El promedio bajó de 79 a 41,8 segundos, un 47 % menos, y la mejor corrida fue de 17,4 segundos. Pasamos de 12 pedidos a n8n a 2, y de 4 errores a ninguno. Las respuestas no empeoraron con el prompt genérico: 12 de 12 tuvieron el estado esperado.

También probamos 6 preguntas nuevas que escribimos nosotros, anotando antes qué esperábamos: bajó de 37,1 a 28,2 segundos. Acá se ve en n8n: antes eran 6 ejecuciones, una por pregunta; ahora es una sola para las 6.

Hay que ser honestos con una cosa: las corridas variaron mucho, de 68,9 a 17,4 segundos, porque lo que tarda Gemini en cada llamada no depende de nosotros. Lo que eliminamos fueron las esperas fijas, los pedidos de más y los errores.»

#### Diapositiva 8 · Lo que aprendimos, los límites y cómo lo verificamos

«Aprendimos a medir antes de cambiar: pensábamos que leer la documentación podía ser lento, y tardaba 21 milisegundos. Que un error que cae cada vez en una consulta distinta no es del código, y había que mirarlo en n8n. Y que el reintento resolvió lo que la pausa no resolvía.

Los límites: Gemini tarda lo que tarda, entre 1,2 y 22,8 segundos por llamada, y n8n corta una ejecución que pase de 60 segundos, así que si Gemini está muy lento conviene usar bloques más chicos. Y Gemini puede equivocarse: por eso existe el estado needs_review, que deriva a una persona.

Lo verificamos con 48 pruebas automáticas, las corridas con Gemini real y fallas provocadas a propósito en un n8n de prueba.

Muchas gracias. Si quieren, lo mostramos funcionando.»

## Si piden verlo funcionando

Antes de entrar: Docker abierto, n8n con "Consultas por bloques" publicado, la terminal en la carpeta del proyecto y
`data/state.json` con las 12 ya procesadas.

1. `python probar_consulta.py "¿Programación Inicial tiene costo?"` → JSON y "Cumple el contrato."
2. Crear `inbox\consulta_020.txt` con "¿Cuándo comienza Herramientas Digitales y en qué horario?" y ejecutar
   `python processor.py` → se manda solo esa (1 pedido); las 12 quedan omitidas. Esperado: `resolved`, 5 de abril de 2027,
   lunes de 09:00 a 11:00, fuente `calendario`.
3. En n8n → **Executions**: abrir la ejecución nueva y mostrar el bucle.
