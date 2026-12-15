"""
Pruebas automáticas del procesador. No necesitan Docker, n8n, Gemini ni internet:
reemplazan la llamada a n8n por respuestas preparadas (unittest.mock).

Cómo ejecutarlas, desde la carpeta del proyecto:
    python -m unittest discover -s tests -v
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import processor  # noqa: E402
from http_client import WebhookError  # noqa: E402
from tablero import generar_tablero, leer_secciones, nombre_institucion  # noqa: E402

KNOWLEDGE = Path(__file__).resolve().parent.parent / "knowledge" / "knowledge_base.md"
CATEGORIAS = ["institucion", "cursos", "inscripciones", "horarios", "calendario", "certificaciones",
              "fuera_de_alcance"]
FUENTES = ["calendario", "certificaciones", "cursos", "inscripciones", "institucion"]


def resultado(id_consulta="c1", **cambios):
    """Resultado de una consulta que cumple el contrato; se pueden cambiar campos para probar errores."""
    base = {"id": id_consulta, "category": "cursos", "status": "resolved",
            "answer": "Es gratuito.", "reason": None, "sources": ["cursos"]}
    base.update(cambios)
    return base


def n8n_que_responde_todo(url, pedido):
    """Simula el flujo de n8n: devuelve un resultado correcto por cada consulta del bloque."""
    return {"resultados": [resultado(c["id"]) for c in pedido["consultas"]]}


def validar(respuesta, id_consulta="c1"):
    return processor.validar_respuesta(respuesta, id_consulta, CATEGORIAS, FUENTES)


# --- 1. Contrato ---------------------------------------------------------------
class ValidacionDelContrato(unittest.TestCase):

    def test_respuesta_resolved_correcta(self):
        self.assertEqual(validar(resultado()), [])

    def test_respuesta_needs_review_correcta(self):
        r = resultado(status="needs_review", answer=None, reason="Falta información.", sources=[])
        self.assertEqual(validar(r), [])

    def test_errores_de_valores_y_coherencia(self):
        casos = [resultado(id="otro"), resultado(category="deportes"), resultado(status="error"),
                 resultado(sources=[]), resultado(reason="algo"),
                 resultado(status="needs_review", reason="Motivo."),          # needs_review con answer
                 resultado(sources=["horarios"]), resultado(sources=["cursos", "cursos"])]
        for r in casos:
            self.assertTrue(validar(r), r)

    def test_tipos_incorrectos_no_rompen_el_programa(self):
        casos = [resultado(category=["cursos"]), resultado(status=1), resultado(sources=[{"x": 1}]),
                 resultado(sources="cursos"), resultado(answer=5), resultado(id=None)]
        for r in casos:
            self.assertTrue(validar(r), r)

    def test_campos_de_mas_o_de_menos(self):
        r = resultado()
        del r["sources"]
        self.assertTrue(validar(r))
        self.assertTrue(validar(resultado(extra="x")))
        self.assertTrue(validar(["no", "es", "objeto"]))

    def test_sirve_para_otra_institucion(self):
        # Con las categorías y fuentes de otra base, la misma respuesta es válida sin tocar el código.
        r = resultado("b1", category="prestamos", sources=["prestamos"])
        self.assertEqual(processor.validar_respuesta(r, "b1", ["prestamos", "fuera_de_alcance"], ["prestamos"]), [])

    def test_fuera_de_alcance_se_agrega_una_sola_vez(self):
        self.assertEqual(processor.categorias_validas({"categories": ["a"]}, []), ["a", "fuera_de_alcance"])
        self.assertEqual(processor.categorias_validas({"categories": ["a", "fuera_de_alcance"]}, []),
                         ["a", "fuera_de_alcance"])

    def test_sin_categorias_se_usan_las_secciones_de_la_base(self):
        self.assertEqual(processor.categorias_validas({}, ["horarios", "socios"]),
                         ["horarios", "socios", "fuera_de_alcance"])


# --- 2. Estado y archivos de consulta ---------------------------------------------
class Estado(unittest.TestCase):

    def test_estado_inexistente_empieza_vacio(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(processor.cargar_estado(Path(d) / "no_existe.json"), {})

    def test_guardar_y_cargar(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "state.json"
            processor.guardar_estado({"c1": resultado()}, ruta)
            self.assertEqual(processor.cargar_estado(ruta)["c1"]["status"], "resolved")

    def test_estados_danados_dan_error_y_no_se_modifican(self):
        for contenido in ['{"c1": {"status": "resol', '{"c1": "hola"}', "[1, 2, 3]"]:
            with tempfile.TemporaryDirectory() as d:
                ruta = Path(d) / "state.json"
                ruta.write_text(contenido, encoding="utf-8")
                with self.assertRaises(processor.EstadoCorruptoError):
                    processor.cargar_estado(ruta)
                self.assertEqual(ruta.read_text(encoding="utf-8"), contenido)

    def test_lee_archivo_con_bom(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "c.txt"
            ruta.write_bytes("﻿¿Hay cursos?\n".encode("utf-8"))
            self.assertEqual(processor.leer_consulta(ruta), "¿Hay cursos?")

    def test_lee_archivo_utf16_de_powershell(self):
        # Así guarda Windows PowerShell 5.1 un archivo creado con: echo "texto" > consulta.txt
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "c.txt"
            ruta.write_bytes("¿Hay cursos?\r\n".encode("utf-16"))
            self.assertEqual(processor.leer_consulta(ruta), "¿Hay cursos?")


# --- 3. Un bloque ----------------------------------------------------------------
class ProcesarBloque(unittest.TestCase):
    CONFIG = {"webhook_url": "url", "knowledge_file": "knowledge/knowledge_base.md"}
    BLOQUE = [("c1", "¿Pregunta uno?"), ("c2", "¿Pregunta dos?")]

    def procesar(self, estado=None, **parche):
        with mock.patch("processor.call_n8n", **parche) as llamada:
            registros = processor.procesar_bloque(self.BLOQUE, self.CONFIG, CATEGORIAS, FUENTES, estado or {})
        return registros, llamada

    def test_un_solo_pedido_con_todo_el_bloque(self):
        registros, llamada = self.procesar(side_effect=n8n_que_responde_todo)
        self.assertEqual(llamada.call_count, 1)
        pedido = llamada.call_args.args[1]
        self.assertEqual(pedido["consultas"], [{"id": "c1", "question": "¿Pregunta uno?"},
                                               {"id": "c2", "question": "¿Pregunta dos?"}])
        self.assertEqual(pedido["archivo_base"], "knowledge_base.md")
        self.assertEqual(pedido["fuentes"], FUENTES)
        self.assertEqual({r["status"] for r in registros.values()}, {"resolved"})

    def test_si_falla_el_pedido_todo_el_bloque_queda_en_error(self):
        registros, _ = self.procesar(side_effect=WebhookError("El Webhook devolvió HTTP 500"))
        self.assertEqual({r["status"] for r in registros.values()}, {"error"})
        self.assertIn("HTTP 500", registros["c1"]["reason"])

    def test_los_intentos_se_acumulan(self):
        anterior = {"c1": {"id": "c1", "status": "error", "reason": "x", "attempts": 2}}
        registros, _ = self.procesar(estado=anterior, side_effect=WebhookError("caído"))
        self.assertEqual(registros["c1"]["attempts"], 3)
        self.assertEqual(registros["c2"]["attempts"], 1)

    def test_fallo_de_una_consulta_no_arrastra_al_bloque(self):
        respuesta = {"resultados": [{"id": "c1", "fallo": "Gemini no respondió: Service unavailable"},
                                    resultado("c2")]}
        registros, _ = self.procesar(return_value=respuesta)
        self.assertEqual(registros["c1"]["status"], "error")
        self.assertIn("Service unavailable", registros["c1"]["reason"])
        self.assertEqual(registros["c2"]["status"], "resolved")

    def test_falta_el_resultado_de_una_consulta(self):
        registros, _ = self.procesar(return_value={"resultados": [resultado("c2")]})
        self.assertEqual(registros["c1"]["status"], "error")
        self.assertEqual(registros["c2"]["status"], "resolved")

    def test_los_resultados_se_buscan_por_id_y_no_por_orden(self):
        respuesta = {"resultados": [resultado("c2", answer="Dos."), resultado("c1", answer="Uno.")]}
        registros, _ = self.procesar(return_value=respuesta)
        self.assertEqual(registros["c1"]["answer"], "Uno.")
        self.assertEqual(registros["c2"]["answer"], "Dos.")

    def test_respuesta_sin_lista_de_resultados(self):
        registros, _ = self.procesar(return_value={"id": "c1"})
        self.assertEqual({r["status"] for r in registros.values()}, {"error"})

    def test_resultado_fuera_de_contrato(self):
        respuesta = {"resultados": [resultado("c1", category="deportes"), resultado("c2")]}
        registros, _ = self.procesar(return_value=respuesta)
        self.assertIn("fuera de contrato", registros["c1"]["reason"])
        self.assertEqual(registros["c2"]["status"], "resolved")


# --- 4. Programa completo ------------------------------------------------------------
def preparar(d, consultas, base=KNOWLEDGE, **extra):
    """Crea un inbox con {nombre: contenido (str o bytes)} y un config.json en la carpeta d."""
    (d / "inbox").mkdir()
    for nombre, contenido in consultas.items():
        ruta = d / "inbox" / f"{nombre}.txt"
        if isinstance(contenido, bytes):
            ruta.write_bytes(contenido)
        else:
            ruta.write_text(contenido, encoding="utf-8")
    config = {"webhook_url": "url", "inbox_dir": str(d / "inbox"), "state_file": str(d / "state.json"),
              "knowledge_file": str(base), "categories": CATEGORIAS[:-1], "block_size": 3, **extra}
    (d / "config.json").write_text(json.dumps(config), encoding="utf-8")
    return d / "config.json"


def ejecutar(config, **parches):
    with mock.patch("sys.argv", ["processor.py", str(config)]), mock.patch("builtins.print"), \
         mock.patch("processor.call_n8n", **parches) as llamada:
        processor.main()
    return llamada


def leer_estado(d):
    return json.loads((d / "state.json").read_text(encoding="utf-8"))


class ProgramaCompleto(unittest.TestCase):

    def test_siete_consultas_en_bloques_de_tres_son_tres_pedidos(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            config = preparar(d, {f"c{i}": f"¿Pregunta {i}?" for i in range(1, 8)})
            llamada = ejecutar(config, side_effect=n8n_que_responde_todo)
            self.assertEqual([len(c.args[1]["consultas"]) for c in llamada.call_args_list], [3, 3, 1])
            self.assertEqual(len(leer_estado(d)), 7)

    def test_inbox_vacio_no_envia_nada(self):
        with tempfile.TemporaryDirectory() as d:
            ejecutar(preparar(Path(d), {})).assert_not_called()

    def test_las_terminadas_no_se_vuelven_a_enviar_y_una_nueva_si(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            config = preparar(d, {"c1": "¿Uno?", "c2": "¿Dos?"})
            ejecutar(config, side_effect=n8n_que_responde_todo)
            ejecutar(config, side_effect=n8n_que_responde_todo).assert_not_called()   # 0 solicitudes
            (d / "inbox" / "c3.txt").write_text("¿Tres?", encoding="utf-8")
            llamada = ejecutar(config, side_effect=n8n_que_responde_todo)
            self.assertEqual(llamada.call_args.args[1]["consultas"], [{"id": "c3", "question": "¿Tres?"}])
            self.assertEqual(sorted(leer_estado(d)), ["c1", "c2", "c3"])

    def test_los_errores_se_reintentan_en_la_proxima_ejecucion(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            config = preparar(d, {"c1": "¿Uno?", "c2": "¿Dos?"})
            ejecutar(config, return_value={"resultados": [{"id": "c1", "fallo": "saturado"}, resultado("c2")]})
            self.assertEqual(leer_estado(d)["c1"]["status"], "error")
            llamada = ejecutar(config, side_effect=n8n_que_responde_todo)
            self.assertEqual(llamada.call_args.args[1]["consultas"], [{"id": "c1", "question": "¿Uno?"}])
            self.assertEqual(leer_estado(d)["c1"]["status"], "resolved")

    def test_un_error_conserva_los_resultados_anteriores(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            config = preparar(d, {"c1": "¿Uno?"})
            ejecutar(config, side_effect=n8n_que_responde_todo)
            (d / "inbox" / "c2.txt").write_text("¿Otra?", encoding="utf-8")
            ejecutar(config, side_effect=WebhookError("caído"))
            self.assertEqual(leer_estado(d)["c1"]["status"], "resolved")   # no se perdió
            self.assertEqual(leer_estado(d)["c2"]["status"], "error")

    def test_consulta_vacia_o_que_no_es_utf8_queda_en_error_sin_enviarse(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            config = preparar(d, {"c1": "   \n", "c2": "¿Inscripción?".encode("latin-1"), "c3": "¿Tres?"})
            llamada = ejecutar(config, side_effect=n8n_que_responde_todo)
            self.assertEqual([c["id"] for c in llamada.call_args.args[1]["consultas"]], ["c3"])
            estado = leer_estado(d)
            self.assertIn("vacía", estado["c1"]["reason"])
            self.assertIn("UTF-8", estado["c2"]["reason"])

    def test_estado_corrupto_no_se_sobrescribe(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            config = preparar(d, {"c1": "¿Uno?"})
            (d / "state.json").write_text("{roto", encoding="utf-8")
            with self.assertRaises(SystemExit):
                ejecutar(config, side_effect=n8n_que_responde_todo)
            self.assertEqual((d / "state.json").read_text(encoding="utf-8"), "{roto")

    def test_guarda_los_tiempos_de_la_corrida(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            config = preparar(d, {"c1": "¿Uno?", "c2": "¿Dos?"})
            ejecutar(config, side_effect=n8n_que_responde_todo)
            lineas = (d / "tiempos.csv").read_text(encoding="utf-8").splitlines()
            self.assertEqual(lineas[0], "fecha;carpeta;consultas;pedidos_a_n8n;segundos;errores")
            fecha, carpeta, consultas, pedidos, segundos, errores = lineas[1].split(";")
            self.assertEqual((carpeta, consultas, pedidos, errores), ("inbox", "2", "1", "0"))
            self.assertIn(",", segundos)                    # coma decimal, para Excel en español


class Configuracion(unittest.TestCase):

    def test_falta_una_clave(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "config.json"
            ruta.write_text('{"webhook_url": "x", "inbox_dir": "inbox"}', encoding="utf-8")
            with self.assertRaises(SystemExit) as salida:
                processor.cargar_config(ruta)
            self.assertIn("state_file", str(salida.exception))

    def test_json_invalido(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "config.json"
            ruta.write_text("{webhook_url: x}", encoding="utf-8")
            with self.assertRaises(SystemExit):
                processor.cargar_config(ruta)

    def test_block_size_invalido(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "config.json"
            ruta.write_text('{"webhook_url": "x", "inbox_dir": "i", "state_file": "s", "block_size": 0}',
                            encoding="utf-8")
            with self.assertRaises(SystemExit):
                processor.cargar_config(ruta)

    def test_inbox_inexistente(self):
        with tempfile.TemporaryDirectory() as d:
            config = preparar(Path(d), {}, inbox_dir=str(Path(d) / "no_existe"))
            with self.assertRaises(SystemExit):
                ejecutar(config)

    def test_base_inexistente_no_envia_nada(self):
        with tempfile.TemporaryDirectory() as d:
            config = preparar(Path(d), {"c1": "¿Uno?"}, knowledge_file=str(Path(d) / "knowledge" / "no.md"))
            with self.assertRaises(SystemExit) as salida:
                ejecutar(config, side_effect=n8n_que_responde_todo)
            self.assertIn("base de conocimiento", str(salida.exception))
            self.assertFalse((Path(d) / "state.json").exists())

    def test_la_base_tiene_que_estar_en_knowledge(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            base = d / "base.md"
            base.write_text("## Horarios\nDe 9 a 18.\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                ejecutar(preparar(d, {"c1": "¿Uno?"}, base=base), side_effect=n8n_que_responde_todo)


# --- 5. Cualquier base de conocimiento -------------------------------------------------
def base_temporal(d, texto, nombre="otra.md"):
    (d / "knowledge").mkdir(exist_ok=True)
    ruta = d / "knowledge" / nombre
    ruta.write_text(texto, encoding="utf-8")
    return ruta


class OtrasBases(unittest.TestCase):

    def test_base_con_lineas_id(self):
        self.assertEqual(sorted(leer_secciones(KNOWLEDGE)), FUENTES)
        self.assertNotIn("ID:", leer_secciones(KNOWLEDGE)["cursos"])

    def test_base_solo_con_titulos(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = base_temporal(Path(d), "# Gimnasio Norte\n\n## Horarios de atención\nDe 7 a 22.\n\n"
                                          "## Precios\nLa cuota es 900 pesos.\n### Detalle\nSin matrícula.\n")
            secciones = leer_secciones(ruta)
            self.assertEqual(sorted(secciones), ["horarios_de_atencion", "precios"])
            self.assertIn("Sin matrícula", secciones["precios"])   # los ### quedan dentro de la sección

    def test_base_sin_titulos_es_una_sola_fuente(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = base_temporal(Path(d), "La farmacia abre de 8 a 20.\nNo hace envíos.\n")
            self.assertEqual(leer_secciones(ruta), {"documento": "La farmacia abre de 8 a 20.\nNo hace envíos."})

    def test_programa_con_base_de_otro_formato_y_sin_categorias(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            base = base_temporal(d, "# Gimnasio Norte - Información\n\n## Horarios\nDe 7 a 22.\n\n"
                                    "## Precios\nLa cuota es 900 pesos.\n")
            config = preparar(d, {"g1": "¿Cuánto sale la cuota?"}, base=base, categories=[])

            def n8n_gimnasio(url, pedido):
                return {"resultados": [resultado("g1", category="precios", sources=["precios"],
                                                 answer="La cuota es 900 pesos.")]}

            llamada = ejecutar(config, side_effect=n8n_gimnasio)
            pedido = llamada.call_args.args[1]
            self.assertEqual(pedido["fuentes"], ["horarios", "precios"])                # leídas de la base
            self.assertEqual(pedido["categorias"], ["horarios", "precios", "fuera_de_alcance"])
            self.assertEqual(pedido["archivo_base"], "otra.md")
            estado = leer_estado(d)
            self.assertEqual(estado["g1"]["status"], "resolved")
            self.assertNotIn("alerta_fuentes", estado["g1"])                            # 900 está en la fuente
            self.assertIn("Gimnasio Norte", (d / "tablero.html").read_text(encoding="utf-8"))

    def test_base_de_la_biblioteca_con_sus_categorias(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            base = base_temporal(d, "# Biblioteca Las Acacias - Base (FICTICIA)\n\n## Fuente: Préstamos\n"
                                    "ID: `prestamos`\n\nHasta 3 libros por 14 días.\n", "biblioteca.md")
            config = preparar(d, {"b1": "¿Cuántos libros puedo llevar?"}, base=base,
                              categories=["prestamos", "socios"])
            llamada = ejecutar(config, return_value={"resultados": [
                resultado("b1", category="prestamos", sources=["prestamos"], answer="Hasta 3 libros por 14 días.")]})
            pedido = llamada.call_args.args[1]
            self.assertEqual(pedido["categorias"], ["prestamos", "socios", "fuera_de_alcance"])
            self.assertEqual(leer_estado(d)["b1"]["status"], "resolved")


# --- 6. Control de fundamentación -------------------------------------------------------
class ControlDeFundamentacion(unittest.TestCase):
    """Los datos (números, horas, correos) de una respuesta resolved tienen que estar en sus fuentes."""

    def setUp(self):
        self.secciones = leer_secciones(KNOWLEDGE)

    def sin_respaldo(self, answer, sources, status="resolved"):
        return processor.datos_sin_respaldo({"status": status, "answer": answer, "sources": sources},
                                            self.secciones)

    def test_datos_respaldados_no_generan_alerta(self):
        self.assertEqual(self.sin_respaldo("Martes y jueves de 19:00 a 21:00, desde el 9 de marzo de 2027.",
                                           ["calendario"]), [])
        self.assertEqual(self.sin_respaldo("Por correo a consultas@centrohorizonte.example.", ["institucion"]), [])

    def test_dato_que_no_esta_en_la_fuente_citada(self):
        # el horario está en calendario, pero la respuesta solo cita cursos
        self.assertEqual(self.sin_respaldo("Se dicta los martes de 19:00 a 21:00.", ["cursos"]), ["19:00", "21:00"])

    def test_dato_inventado(self):
        self.assertEqual(self.sin_respaldo("Cuesta 1500 pesos por mes.", ["cursos"]), ["1500"])

    def test_derivadas_no_se_controlan(self):
        self.assertEqual(self.sin_respaldo(None, [], status="needs_review"), [])

    def test_numeros_con_letras_y_horas_con_cero(self):
        # la base dice "ocho semanas", "dos semanas" y "09:00"
        self.assertEqual(self.sin_respaldo("Dura 8 semanas y la constancia llega en 2 semanas.",
                                           ["cursos", "certificaciones"]), [])
        self.assertEqual(self.sin_respaldo("Los lunes de 9:00 a 11:00.", ["calendario"]), [])

    def test_un_numero_dentro_de_otro_no_cuenta(self):
        # "6" no está respaldado por el "16" de la base
        self.assertEqual(self.sin_respaldo("Se requiere tener al menos 6 años.", ["inscripciones"]), ["6"])


# --- 7. Tablero ------------------------------------------------------------------------
class Tablero(unittest.TestCase):

    def test_genera_html_y_escapa_texto(self):
        with tempfile.TemporaryDirectory() as d:
            estado = {"c1": resultado(question="<script>alert(1)</script>")}
            html = generar_tablero(estado, KNOWLEDGE, Path(d) / "t.html").read_text(encoding="utf-8")
            self.assertIn("Resuelta (1)", html)
            self.assertNotIn("<script>alert(1)</script>", html)
            self.assertIn("Programación Inicial", html)   # muestra el texto de la fuente citada

    def test_el_titulo_sale_de_la_base(self):
        self.assertEqual(nombre_institucion(KNOWLEDGE), "Centro Horizonte")
        with tempfile.TemporaryDirectory() as d:
            base = base_temporal(Path(d), "Sin título\n## X\nTexto.\n")
            self.assertEqual(nombre_institucion(base), "Consultas")
            html = generar_tablero({}, base, Path(d) / "t.html").read_text(encoding="utf-8")
            self.assertIn("<h1>Consultas · Tablero de revisión de consultas</h1>", html)


if __name__ == "__main__":
    unittest.main()
