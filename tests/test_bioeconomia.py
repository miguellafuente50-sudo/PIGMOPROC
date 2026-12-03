import unittest

from backend.services.bioeconomia import (
    precio_por_talla,
    ingresos_cosecha,
    coste_alimentacion,
    coste_total,
    beneficio,
    precio_equilibrio,
    beneficio_incremental
)


class TestBioeconomia(unittest.TestCase):

    def test_precio_talla(self):
        precios = [
            (18, 21, 4.00),
            (21, 25, 4.20)
        ]

        self.assertAlmostEqual(
            float(precio_por_talla(21, precios)), 4.20
        )

    def test_talla_sin_precio(self):
        with self.assertRaises(ValueError):
            precio_por_talla(30, [(18, 21, 4)])

    def test_ingresos(self):
        self.assertEqual(
            ingresos_cosecha(10000, 4), 40000
        )

    def test_alimentacion(self):
        self.assertEqual(
            coste_alimentacion(1600, 1.10), 1760
        )

    def test_costes(self):
        self.assertEqual(
            coste_total(1760, 240), 2000
        )

    def test_beneficio(self):
        self.assertEqual(
            beneficio(40000, 30000), 10000
        )

    def test_precio_equilibrio(self):
        self.assertEqual(
            precio_equilibrio(30000, 10000), 3
        )

    def test_beneficio_incremental(self):
        self.assertEqual(
            beneficio_incremental(40000, 43218, 2000),
            1218
        )

    def test_perdida_incremental(self):
        self.assertEqual(
            beneficio_incremental(40000, 41000, 2000),
            -1000
        )