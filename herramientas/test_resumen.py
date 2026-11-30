"""Pruebas del resumen por comunidad. Uso: python -m unittest discover herramientas"""
import unittest

from resumen import estado_mas_avanzado, resumir, tabla_situacion, validar


def fila(fila, anio, estado, cuerpo="0590", plazas=""):
    return {"fila": fila, "anio": str(anio), "estado": estado, "cuerpo": cuerpo, "plazas": str(plazas)}


class EstadoMasAvanzado(unittest.TestCase):
    def test_gana_el_mas_avanzado(self):
        self.assertEqual(estado_mas_avanzado(["Anuncio", "OEP publicada", "Borrador"]), "OEP publicada")
        self.assertEqual(estado_mas_avanzado(["Borrador", "Convocada"]), "Convocada")

    def test_ignora_mayusculas(self):
        self.assertEqual(estado_mas_avanzado(["acordada en mesa"]), "Acordada en mesa")

    def test_sin_filas_es_sin_datos(self):
        self.assertEqual(estado_mas_avanzado([]), "Sin datos")

    def test_estado_desconocido_falla(self):
        with self.assertRaises(ValueError):
            estado_mas_avanzado(["Publicada"])


class Resumir(unittest.TestCase):
    FILAS = [
        fila("Navarra (castellano)", 2027, "Convocada", plazas=608),
        fila("Navarra (euskera)", 2027, "Convocada", "0592", 114),
        fila("Murcia", 2027, "Anuncio", "", 2000),
        fila("Andalucía", 2027, "Anuncio", ""),
        fila("Andalucía", 2027, "OEP publicada", "0597", 806),
        fila("País Vasco (superada)", 2027, "Borrador", "0597", 1825),
    ]

    def test_el_total_es_la_suma_de_las_filas(self):
        r = resumir(self.FILAS)
        self.assertEqual(r[("Navarra", 2027)]["plazas"], 722)
        self.assertEqual(r[("Andalucía", 2027)]["plazas"], 806)

    def test_estado_de_la_comunidad(self):
        self.assertEqual(resumir(self.FILAS)[("Andalucía", 2027)]["estado"], "OEP publicada")

    def test_por_fila_separa_navarra(self):
        r = resumir(self.FILAS, por="fila")
        self.assertEqual(r[("Navarra (euskera)", 2027)]["plazas"], 114)
        self.assertNotIn(("Navarra", 2027), r)

    def test_cuerpos_con_nombre_corto(self):
        self.assertEqual(resumir(self.FILAS)[("Navarra", 2027)]["cuerpos"], ["Secundaria", "Escuelas Oficiales de Idiomas"])

    def test_filtro_por_cuerpo(self):
        r = resumir(self.FILAS, cuerpos={"0597"})
        self.assertEqual(set(r), {("Andalucía", 2027)})

    def test_filas_superadas_no_cuentan(self):
        self.assertNotIn(("País Vasco", 2027), resumir(self.FILAS))


class Validar(unittest.TestCase):
    def test_nota_sin_filas(self):
        errores = validar([fila("Murcia", 2027, "Anuncio")], [{"comunidad": "Galicia", "anio": "2027"}])
        self.assertEqual(len(errores), 1)
        self.assertIn("Galicia", errores[0])

    def test_estado_desconocido(self):
        self.assertTrue(validar([fila("Murcia", 2027, "Publicadísima")], []))

    def test_todo_bien(self):
        self.assertEqual(validar([fila("Murcia", 2027, "Anuncio")], [{"comunidad": "Murcia", "anio": "2027"}]), [])


class TablaSituacion(unittest.TestCase):
    def test_cifra_mas_alta_entre_2025_y_2027(self):
        r = resumir([fila("Cataluña", 2025, "Convocada", plazas=495), fila("Cataluña", 2027, "Convocada", plazas=1140),
                     fila("Asturias", 2025, "Convocada", plazas=770), fila("Asturias", 2027, "OEP publicada", plazas=336)])
        t = tabla_situacion(r).splitlines()
        self.assertEqual(t[2], "| Cataluña | 1.140 | 2027 | Convocatoria |")
        self.assertEqual(t[3], "| Asturias | 770 | 2025 | Convocatoria |")


if __name__ == "__main__":
    unittest.main()
