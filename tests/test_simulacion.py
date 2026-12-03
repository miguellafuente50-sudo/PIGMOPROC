import unittest

from backend.services.simulacion import (
    peso_futuro,
    poblacion_futura,
    alimento_diario,
    simular_cultivo
)


class TestSimulacion(unittest.TestCase):

    def test_peso_futuro(self):
        self.assertAlmostEqual(
            peso_futuro(20, 0.15), 20.15
        )

    def test_poblacion_futura(self):
        self.assertAlmostEqual(
            poblacion_futura(500000, 0.002), 499000
        )

    def test_alimento_diario(self):
        self.assertAlmostEqual(
            alimento_diario(10000, 10200, 0.02), 202
        )

    def test_simulacion(self):

        resultado = simular_cultivo(
            500000, 20, 7, 0.15,
            0.002, 0.02, 1.10, 35
        )

        self.assertEqual(len(resultado), 8)

        self.assertAlmostEqual(
            resultado[-1]["peso_g"], 21.05
        )

        self.assertAlmostEqual(
            resultado[-1]["poblacion"],
            500000 * (1 - 0.002) ** 7
        )

    def test_costes_acumulados(self):

        resultado = simular_cultivo(
            500000, 20, 7, 0.15,
            0.002, 0.02, 1.10, 35
        )

        self.assertAlmostEqual(
            resultado[-1]["coste_acumulado"],
            sum(fila["coste_diario"] for fila in resultado)
        )

    def test_mortalidad_invalida(self):

        with self.assertRaises(ValueError):
            simular_cultivo(
                500000, 20, 7, 0.15,
                1.5, 0.02, 1.10, 35
            )
            