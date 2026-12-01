"""Pruebas del formato ligero. Uso: python -m unittest discover -s herramientas"""
import json
import unittest

from compacto import ORDEN, expandir, texto

LIGERO = {
    "generado": "2026-12-01",
    "formato": "compacto",
    "cuerpos": {"0590": ["Profesores de Enseñanza Secundaria", "Secundaria"]},
    "requisitos": ["Hay que acreditar el C1 de catalán."],
    "convocatorias": [{"tipo": "ordinaria", "procedimiento": "concurso_oposicion", "normativa": "RD 276/2007",
                       "inicio_plazo": "2026-11-19", "fin_plazo": "2026-12-02", "fecha_examen": None,
                       "observaciones": "Resolución EDF/4211/2026.", "enlace": "https://web.gencat.cat/x"}],
    "plazas": [
        {"id": "a", "anio": 2027, "lista": "Cataluña", "lista_id": "cataluna", "cuerpo": "0590", "codigo": "006",
         "especialidad": "Matemáticas", "plazas": 143, "estado": "convocada", "requisito_linguistico": "Catalán C1",
         "conv": 0, "req": 0, "nota": "Código MA", "fuentes": ["https://web.gencat.cat/x", "DOGC"]},
        {"id": "b", "anio": 2027, "lista": "Murcia", "lista_id": "murcia", "plazas": 2000, "estado": "previsto"},
    ],
}


class Expandir(unittest.TestCase):
    def test_plaza_con_convocatoria(self):
        a = expandir(LIGERO)[0]
        self.assertEqual(list(a), ORDEN)
        self.assertEqual(a["cuerpo_corto"], "Secundaria")
        self.assertEqual(a["observaciones"], "Código MA. Resolución EDF/4211/2026.")
        self.assertEqual(a["fuentes"], ["https://web.gencat.cat/x", "DOGC"], "el enlace no se repite si ya está")
        self.assertEqual(a["requisito_detalle"], "Hay que acreditar el C1 de catalán.")

    def test_plaza_sin_convocatoria(self):
        b = expandir(LIGERO)[1]
        self.assertEqual((b["tipo"], b["procedimiento"], b["cuerpo"], b["fuentes"]), ("ordinaria", "concurso_oposicion", None, []))

    def test_plazas_completas_no_se_tocan(self):
        plazas = [{"id": "x"}]
        self.assertIs(expandir({"plazas": plazas}), plazas)


class Texto(unittest.TestCase):
    def test_una_plaza_por_linea_y_json_valido(self):
        t = texto(LIGERO)
        self.assertEqual(json.loads(t), LIGERO)
        lineas = t.splitlines()
        self.assertTrue(any(l.startswith('{"id":"a"') for l in lineas))
        self.assertTrue(any(l.startswith('{"id":"b"') for l in lineas))


if __name__ == "__main__":
    unittest.main()
