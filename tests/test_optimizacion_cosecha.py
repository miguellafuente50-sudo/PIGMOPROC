import unittest

from backend.services.simulacion import simular_cultivo

from backend.services.optimizacion_cosecha import (
    evaluar_alternativas,
    optimizar_cosecha
)


class TestOptimizacionCosecha(unittest.TestCase):

    def setUp(self):

        self.tabla_precios = [
            (18, 21, 4),
            (21, 25, 4.20)
        ]

        self.simulacion = simular_cultivo(
            500000, 20, 28,
            0.15, 0.002, 0.02,
            1.10, 35
        )

        self.alternativas = evaluar_alternativas(
            self.simulacion,
            self.tabla_precios,
            coste_cosecha_fijo=500
        )

    def test_numero_alternativas(self):
        self.assertEqual(len(self.alternativas), 29)

    def test_valor_actual(self):
        self.assertEqual(
            self.alternativas[0]["valor_neto"],
            39500
        )

    def test_continuar(self):

        resultado = optimizar_cosecha(
            self.alternativas,
            beneficio_minimo=500
        )

        self.assertEqual(resultado["decision"], "CONTINUAR")
        self.assertEqual(resultado["dias_recomendados"], 7)

    def test_beneficio_insuficiente(self):

        resultado = optimizar_cosecha(
            self.alternativas,
            beneficio_minimo=5000
        )

        self.assertEqual(resultado["decision"], "COSECHAR")
        self.assertEqual(resultado["dias_recomendados"], 0)

    def test_horizonte_limitado(self):

        alternativas = evaluar_alternativas(
            self.simulacion,
            self.tabla_precios,
            dias_maximos=3
        )

        self.assertEqual(len(alternativas), 4)

    def test_precio_no_disponible(self):

        alternativas = evaluar_alternativas(
            self.simulacion,
            [(25, 30, 5)]
        )

        with self.assertRaises(ValueError):
            optimizar_cosecha(alternativas)