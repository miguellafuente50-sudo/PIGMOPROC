import unittest

from backend.services.indicadores import (
    densidad_siembra,
    supervivencia,
    biomasa,
    rendimiento,
    crecimiento,
    adg,
    fca,
    coste_alimentacion,
    talla_comercial_kg
)


class TestIndicadores(unittest.TestCase):

    def test_densidad(self):
        self.assertAlmostEqual(
            densidad_siembra(500000, 5), 10
        )

    def test_supervivencia(self):
        self.assertAlmostEqual(
            supervivencia(500000, 450000), 90
        )

    def test_biomasa(self):
        self.assertAlmostEqual(
            biomasa(450000, 20), 9000
        )

    def test_rendimiento(self):
        self.assertAlmostEqual(
            rendimiento(9000, 5), 1800
        )

    def test_crecimiento(self):
        self.assertAlmostEqual(
            crecimiento(20, 18), 2
        )

    def test_adg(self):
        self.assertAlmostEqual(
            adg(20, 18, 7), 2 / 7
        )

    def test_fca(self):
        self.assertAlmostEqual(
            fca(1350, 8100, 9000), 1.5
        )

    def test_coste(self):
        self.assertAlmostEqual(
            coste_alimentacion(1350, 1.10), 1485
        )

    def test_talla(self):
        self.assertAlmostEqual(
            talla_comercial_kg(20), 50
        )

    def test_area_invalida(self):
        with self.assertRaises(ValueError):
            densidad_siembra(500000, 0)

    def test_fca_sin_crecimiento(self):
        self.assertIsNone(
            fca(100, 1000, 1000)
        )