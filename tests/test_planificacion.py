import unittest

from backend.services.planificacion import (
    simular_desde_siembra,
    evaluar_planificacion,
    optimizar_planificacion
)


class TestPlanificacion(unittest.TestCase):

    def test_etapas(self):

        datos = simular_desde_siembra(1000, 2, [
            ("Inicial", 2, 0.1, 0.01, 0),
            ("Engorde", 1, 0.2, 0.02, 0)
        ])

        self.assertEqual(len(datos), 4)

        self.assertAlmostEqual(
            datos[0]["peso_g"], 0.002
        )

        self.assertAlmostEqual(
            datos[-1]["peso_g"], 0.402
        )

        self.assertAlmostEqual(
            datos[-1]["poblacion"],
            1000 * 0.99**2 * 0.98
        )

    def test_costes(self):

        datos = simular_desde_siembra(
            1000,
            1000,
            [("Prueba", 1, 1, 0, 0)]
        )

        alternativas = evaluar_planificacion(
            datos,
            [(2, 3, 10)],
            1, 1000, 3, 1, 1,
            coste_preparacion=2,
            coste_cosecha_fijo=1
        )

        self.assertEqual(len(alternativas), 1)
        self.assertEqual(alternativas[0]["costes_totales"], 7)
        self.assertEqual(alternativas[0]["beneficio_ciclo"], 13)

    def test_criterios(self):

        datos = [
            {
                "dia": 100,
                "beneficio_ciclo": 100,
                "beneficio_ha_anio": 300
            },
            {
                "dia": 150,
                "beneficio_ciclo": 110,
                "beneficio_ha_anio": 250
            }
        ]

        resultado_ciclo = optimizar_planificacion(
            datos, "beneficio_ciclo"
        )

        resultado_anual = optimizar_planificacion(datos)

        self.assertEqual(
            resultado_ciclo["mejor_alternativa"]["dia"], 150
        )

        self.assertEqual(
            resultado_anual["mejor_alternativa"]["dia"], 100
        )

    def test_sin_alternativas(self):

        resultado = optimizar_planificacion([])

        self.assertEqual(resultado["decision"], "REVISAR")

    def test_perdida(self):

        datos = [{
            "dia": 100,
            "beneficio_ciclo": -50,
            "beneficio_ha_anio": -100
        }]

        resultado = optimizar_planificacion(datos)

        self.assertEqual(resultado["decision"], "NO_SEMBRAR")

    def test_tasa_invalida(self):

        with self.assertRaises(ValueError):

            simular_desde_siembra(
                1000, 2,
                [("Inicial", 2, 0.1, 1.1, 0)]
            )