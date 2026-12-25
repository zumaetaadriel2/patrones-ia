"""Pruebas con los datos inventados de ejemplos/demo. Uso: python -m unittest discover tests"""
import contextlib, csv, io, json, pathlib, shutil, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import anki, app, cruzar, guia  # noqa: E402

CFG = json.loads((ROOT / "ejemplos/demo/config/essalud.json").read_text(encoding="utf-8"))


def ap(fuente, anio):
    return {"fuente": fuente, "anio": anio}


def reg(anios, inciertos=()):
    return {"anios_ajustados": list(anios), "anios_inciertos": list(inciertos)}


class Anios(unittest.TestCase):
    def test_resta_un_anio_solo_en_los_anios_configurados(self):
        self.assertEqual(cruzar.resumen([ap("academia_a", 2019)], CFG)["anios_ajustados"], [2018])
        self.assertEqual(cruzar.resumen([ap("academia_a", 2020)], CFG)["anios_ajustados"], [2020])
        self.assertEqual(cruzar.resumen([ap("banco_base", 2019)], CFG)["anios_ajustados"], [2019])

    def test_anio_incierto_se_confirma_con_otra_fuente(self):
        self.assertEqual(cruzar.resumen([ap("academia_a", 2023)], CFG)["anios_inciertos"], [2023])
        self.assertEqual(cruzar.resumen([ap("academia_a", 2023), ap("banco_base", 2023)], CFG)["anios_inciertos"], [])

    def test_etiqueta_erronea_solo_se_descarta_si_otra_fuente_la_contradice(self):
        self.assertEqual(cruzar.resumen([ap("academia_b", 2016), ap("banco_base", 2009)], CFG)["anios_ajustados"], [2009])
        self.assertEqual(cruzar.resumen([ap("academia_b", 2016)], CFG)["anios_ajustados"], [2016])


class Conteo(unittest.TestCase):
    def test_anios_seguidos_cuentan_como_un_examen(self):
        self.assertEqual(guia.minimo([reg([2016, 2017])])[2], 1)
        self.assertEqual(guia.minimo([reg([2016]), reg([2018])])[2], 2)

    def test_tres_anios_seguidos_son_al_menos_dos_examenes(self):
        self.assertEqual(guia.minimo([reg([2016, 2017, 2018])])[2], 2)

    def test_anio_incierto_usa_el_conteo_mas_bajo(self):
        self.assertEqual(guia.minimo([reg([2011]), reg([2013], [2013])])[2], 1)

    def test_sin_anio(self):
        ex, inc, n = guia.minimo([reg([])])
        self.assertEqual((n, guia.lista({"ex": ex, "inc": inc})), (0, "sin año"))


class Parecido(unittest.TestCase):
    def test_ignora_tildes_y_mayusculas(self):
        self.assertEqual(cruzar.words("ATONÍA Uterina"), cruzar.words("atonia uterina"))

    def test_mismo_enunciado_con_otras_alternativas_no_es_equivalente(self):
        self.assertFalse(cruzar.es_equivalente((1.0, 0.0, "x")))
        self.assertTrue(cruzar.es_equivalente((0.7, 0.9, "x")))


class Demo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = pathlib.Path(tmp.name) / "demo"
        shutil.copytree(ROOT / "ejemplos/demo", self.base, ignore=shutil.ignore_patterns("proc", "guias"))
        with contextlib.redirect_stdout(io.StringIO()):
            cruzar.main(["--base", str(self.base)])

    def test_une_repetidas_y_separa_las_sueltas(self):
        datos = json.loads((self.base / "data/proc/apariciones.json").read_text(encoding="utf-8"))
        self.assertEqual(datos["preguntas"]["ESS_BASE_OBST_001"]["anios_ajustados"], [2018])
        self.assertEqual(datos["preguntas"]["ESS_BASE_OBST_002"]["anios_ajustados"], [2009])
        self.assertEqual(datos["preguntas"]["ESS_BASE_OBST_003"]["anios_ajustados"], [2012, 2018])
        self.assertEqual([s["rid"] for s in datos["sueltas"]], ["ESS_AA_OBST_003"])

    def test_genera_la_guia(self):
        with contextlib.redirect_stdout(io.StringIO()):
            guia.main(["--base", str(self.base)])
        texto = (self.base / "guias/essalud/ginecologia-obstetricia.md").read_text(encoding="utf-8")
        self.assertIn("**5 patrones** sacados de 5 de las 6 preguntas", texto)
        self.assertIn("Desprendimiento prematuro de placenta** ★★ · DEMO-001", texto)
        self.assertIn("Placenta previa** ★ 🤖 · DEMO-002", texto)
        self.assertIn("Evidencia: 2018, 2023?", texto)
        self.assertIn("- 📘 Guía actual: Texto inventado", texto)

    def test_cada_especialidad_tiene_su_guia(self):
        with contextlib.redirect_stdout(io.StringIO()):
            guia.main(["--base", str(self.base)])
        texto = (self.base / "guias/essalud/cirugia.md").read_text(encoding="utf-8")
        self.assertIn("**1 patrones** sacados de 1 de las 1 preguntas", texto)
        self.assertNotIn("DEMO-001", texto)

    def test_una_guia_puede_reunir_varias_especialidades(self):
        ruta = self.base / "config/essalud.json"
        cfg = json.loads(ruta.read_text(encoding="utf-8"))
        cfg["especialidades"][1].update(nombre="Área agrupada", incluye=["Cirugía", "Ginecología y Obstetricia"])
        ruta.write_text(json.dumps(cfg), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            guia.main(["--base", str(self.base)])
        texto = (self.base / "guias/essalud/cirugia.md").read_text(encoding="utf-8")
        self.assertIn("# Patrones EsSalud: Área agrupada", texto)
        self.assertIn("sacados de 1 de las 7 preguntas", texto)

    def test_una_pregunta_usada_en_otra_especialidad_no_sale_como_sin_patron(self):
        ruta = self.base / "data/patrones/essalud"
        gyo = json.loads((ruta / "gyo.json").read_text(encoding="utf-8"))
        gyo[0]["preguntas"].append("ESS_BASE_CIRU_001")
        gyo[0]["revision"]["ESS_BASE_CIRU_001"] = "distinta: es de otra especialidad"
        (ruta / "gyo.json").write_text(json.dumps(gyo), encoding="utf-8")
        (ruta / "cir.json").write_text("[]", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            guia.main(["--base", str(self.base)])
        texto = (self.base / "guias/essalud/cirugia.md").read_text(encoding="utf-8")
        self.assertIn("ya están en patrones de otra: 1.", texto)
        self.assertNotIn("BASE_CIRU_001", texto)

    def test_falla_si_dos_especialidades_repiten_un_codigo(self):
        ruta = self.base / "data/patrones/essalud/cir.json"
        ruta.write_text(ruta.read_text(encoding="utf-8").replace("DEMO-101", "DEMO-001"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "repetidos: .*DEMO-001"):
            guia.cargar(self.base)

    def test_la_guia_actual_no_cambia_la_respuesta(self):
        patrones = {p["id"]: p for p in app.datos(guia.cargar(self.base)[0])["patrones"]}
        self.assertEqual(patrones["DEMO-004"]["respuesta"], "Atonía uterina")
        self.assertIn("Texto inventado", patrones["DEMO-004"]["guia"])
        self.assertIsNone(patrones["DEMO-001"]["guia"])
        self.assertEqual(patrones["DEMO-101"]["esp"], "Cirugía")

    def test_las_fijas_son_las_que_cayeron_en_dos_examenes_o_mas(self):
        patrones = guia.cargar(self.base)[0][0]["patrones"]
        fijas = guia.fijas(patrones)
        self.assertEqual({p["id"] for p in fijas}, {p["id"] for p in patrones if p["n"] >= 2})
        self.assertIn("DEMO-001", {p["id"] for p in fijas})
        self.assertNotIn("DEMO-002", {p["id"] for p in fijas})

    def test_la_clave_de_una_pregunta_suelta_no_es_de_ia(self):
        patrones = {p["id"]: p for e in guia.cargar(self.base)[0] for p in e["patrones"]}
        self.assertFalse(patrones["DEMO-003"]["ia"])  # solo tiene una suelta, con clave de su fuente
        self.assertTrue(patrones["DEMO-002"]["ia"])

    def test_falla_si_un_id_no_existe(self):
        ruta = self.base / "data/patrones/essalud/gyo.json"
        patrones = json.loads(ruta.read_text(encoding="utf-8"))
        patrones[0]["preguntas"].append("ESS_NO_EXISTE_001")
        ruta.write_text(json.dumps(patrones), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "ESS_NO_EXISTE_001"):
            guia.cargar(self.base)

    def cambiar_revision(self, valor):
        """Cambia la revisión de una pregunta de DEMO-001, que es ★★."""
        ruta = self.base / "data/patrones/essalud/gyo.json"
        patrones = json.loads(ruta.read_text(encoding="utf-8"))
        patrones[0]["revision"]["ESS_AA_OBST_001"] = valor
        ruta.write_text(json.dumps(patrones), encoding="utf-8")

    def test_falla_si_un_patron_repetido_tiene_preguntas_sin_revisar(self):
        for valor in ("", "distinta: "):
            self.cambiar_revision(valor)
            with self.assertRaisesRegex(ValueError, "DEMO-001: falta revisar ESS_AA_OBST_001"):
                guia.cargar(self.base)

    def test_no_cuenta_una_pregunta_que_pide_otra_cosa(self):
        self.cambiar_revision("distinta: pide la conducta")
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            guia.main(["--base", str(self.base)])
        self.assertIn("No cuenta en DEMO-001 ★: ESS_AA_OBST_001, pide la conducta", salida.getvalue())

    def test_genera_la_app_sin_datos_de_las_preguntas(self):
        with contextlib.redirect_stdout(io.StringIO()):
            app.main(["--base", str(self.base)])
        html = (self.base / "guias/essalud/app/index.html").read_text(encoding="utf-8")
        self.assertIn('"id":"DEMO-005"', html)
        self.assertNotIn("__DATOS__", html)
        for privado in ("ESS_", "OBST_00", "CIRU_00", "academia_a", "banco_base"):
            self.assertNotIn(privado, html)

    def test_la_app_no_repite_el_titulo_trampa(self):
        self.assertEqual(app.trampa({"distincion": "Trampa: «referir» sin la dosis"}), "«referir» sin la dosis")
        self.assertEqual(app.trampa({"distincion": "Trampas: alcalosis"}), "Alcalosis")
        self.assertIsNone(app.trampa({"distincion": None}))

    def test_la_app_lleva_que_marcar_y_avisa_de_la_trampa_sin_revisar(self):
        especialidades = guia.cargar(self.base)[0]
        especialidades[0]["patrones"][0].update(marca="La primera, si está", trampa_ia=True)
        uno, *resto = app.datos(especialidades)["patrones"]
        self.assertEqual((uno["marca"], uno["trampa_ia"]), ("La primera, si está", True))
        self.assertTrue(all(p["marca"] is None and p["trampa_ia"] is False for p in resto))

    def test_anki_reparte_cada_patron_en_el_mazo_de_su_curso(self):
        patrones = [p for e in guia.cargar(self.base)[0] for p in e["patrones"]]
        uno = patrones[0]
        (self.base / "data/anki").mkdir()
        (self.base / "data/anki/essalud.json").write_text(json.dumps(
            {uno["id"]: {"pregunta": "~¿Valor <5; o más?", "pepa": "La pepa", "trampa": "No debe reemplazar a la del patrón"}}), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            anki.main(["--base", str(self.base)])
        with open(self.base / "guias/essalud/anki-essalud.csv", encoding="utf-8", newline="") as f:
            lineas = list(csv.reader(f, delimiter=";"))
        filas = [x for x in lineas if not x[0].startswith("#")]
        self.assertIn(["#deck column:3"], lineas)
        self.assertEqual(len(filas), len(patrones))
        self.assertTrue(all(len(x) == 3 and x[2].startswith("EsSalud::") for x in filas))
        por_curso = [x for a in (self.base / "guias/essalud/anki-por-curso").glob("*.csv")
                     for x in csv.reader(a.read_text(encoding="utf-8").splitlines(), delimiter=";")]
        self.assertEqual(sorted(por_curso), sorted(x[:2] for x in filas))
        pregunta, respuesta, _ = next(x for x in filas if uno["id"] in x[1])
        self.assertTrue(pregunta.endswith("¿Valor &lt;5; o más?"))
        self.assertIn("<b>Pepa:</b> La pepa", respuesta)
        self.assertNotIn("No debe reemplazar", respuesta)

    def test_el_curso_de_anki_es_el_tema_solo_si_todos_los_temas_son_especialidades(self):
        def cursos(nombre, temas, **mas):
            area = {"nombre": nombre, "patrones": [{"tema": t} for t in temas], **mas}
            return [anki.curso(p, area) for p in area["patrones"]]
        self.assertEqual(cursos("Piel y Ojos", ["Dermatología", "Oftalmología"], incluye=["Dermatología", "Oftalmología"]),
                         ["Dermatología", "Oftalmología"])
        self.assertEqual(cursos("Básicas", ["Bioquímica", "Huesos"], incluye=["Bioquímica", "Anatomía"]), ["Básicas"] * 2)
        self.assertEqual(cursos("Cardiología", ["Arritmias"]), ["Cardiología"])

    def test_deja_el_worker_junto_a_la_carpeta_de_la_app(self):
        with contextlib.redirect_stdout(io.StringIO()):
            app.main(["--base", str(self.base)])
        worker = (self.base / "guias/essalud/worker.js").read_text(encoding="utf-8")
        self.assertIn('from "./app/index.html"', worker)

    def test_limpio_solo_pone_mayuscula_si_el_texto_empezaba_con_un_id(self):
        self.assertEqual(guia.limpio("`A_1` pide otra cosa"), "Una pregunta pide otra cosa")
        self.assertEqual(guia.limpio("pH >4,5"), "pH >4,5")

    def test_la_app_dice_en_cuantos_examenes_cayo_cada_patron(self):
        especialidades = guia.cargar(self.base)[0]
        contados = {p["id"]: p["n"] for e in especialidades for p in e["patrones"]}
        self.assertEqual({p["id"]: p["n"] for p in app.datos(especialidades)["patrones"]}, contados)

    def test_la_app_lleva_los_anios_de_cada_patron_solo_si_estan_confirmados(self):
        patron = {"ex": [[2016, 2017], [2023]], "inc": {2023}, "n": 2}
        self.assertEqual(app.anios(patron), [2016, 2017, 2023])
        self.assertEqual(app.anios({**patron, "n": 0}), [])
        for p in app.datos(guia.cargar(self.base)[0])["patrones"]:
            self.assertLessEqual(set(p["inciertos"]), set(p["anios"]))

    def test_un_texto_no_puede_cerrar_el_script_de_la_app(self):
        especialidades = guia.cargar(self.base)[0]
        especialidades[0]["patrones"][0]["pistas"] = "</script><b>"
        self.assertNotIn("</script><b>", app.pagina(especialidades))


if __name__ == "__main__":
    unittest.main()
