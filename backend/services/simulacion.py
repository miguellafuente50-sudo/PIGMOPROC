import math

from backend.services.indicadores import biomasa, fca


def peso_futuro(peso_actual_g, crecimiento_diario_g):
    return peso_actual_g + crecimiento_diario_g


def poblacion_futura(poblacion_actual, mortalidad_diaria):
    return poblacion_actual * (1 - mortalidad_diaria)


def alimento_diario(biomasa_anterior, biomasa_actual, tasa_alimentacion):
    biomasa_media = (biomasa_anterior + biomasa_actual) / 2

    return biomasa_media * tasa_alimentacion


def simular_cultivo(
    poblacion_inicial,
    peso_inicial_g,
    dias,
    crecimiento_diario_g,
    mortalidad_diaria,
    tasa_alimentacion,
    precio_alimento,
    coste_operativo_diario
):

    parametros = [
        poblacion_inicial,
        peso_inicial_g,
        crecimiento_diario_g,
        mortalidad_diaria,
        tasa_alimentacion,
        precio_alimento,
        coste_operativo_diario
    ]

    if any(not math.isfinite(v) or v < 0 for v in parametros):
        raise ValueError("Los parámetros deben ser finitos y no negativos")

    if poblacion_inicial <= 0 or peso_inicial_g <= 0:
        raise ValueError("La población y el peso inicial deben ser positivos")

    if not isinstance(dias, int) or dias < 0:
        raise ValueError("Los días deben ser un entero no negativo")

    if mortalidad_diaria > 1 or tasa_alimentacion > 1:
        raise ValueError("Las tasas deben estar entre 0 y 1")

    resultados = []

    poblacion = poblacion_inicial
    peso = peso_inicial_g

    biomasa_inicial = biomasa(poblacion, peso)
    biomasa_actual = biomasa_inicial

    alimento_acumulado = 0
    coste_acumulado = 0

    resultados.append({
        "dia": 0,
        "peso_g": peso,
        "poblacion": poblacion,
        "supervivencia_pct": 100,
        "biomasa_kg": biomasa_actual,
        "mortalidad_individuos": 0,
        "alimento_diario_kg": 0,
        "alimento_acumulado_kg": 0,
        "coste_diario": 0,
        "coste_acumulado": 0,
        "fca_acumulado": None
    })

    for dia in range(1, dias + 1):

        poblacion_anterior = poblacion
        biomasa_anterior = biomasa_actual

        # Evolución biológica
        peso = peso_futuro(peso, crecimiento_diario_g)

        poblacion = poblacion_futura(
            poblacion,
            mortalidad_diaria
        )

        mortalidad = poblacion_anterior - poblacion

        biomasa_actual = biomasa(poblacion, peso)

        supervivencia = poblacion / poblacion_inicial * 100

        # Alimentación
        alimento = alimento_diario(
            biomasa_anterior,
            biomasa_actual,
            tasa_alimentacion
        )

        alimento_acumulado += alimento

        # Costes
        coste_diario = (
            alimento * precio_alimento
            + coste_operativo_diario
        )

        coste_acumulado += coste_diario

        # Eficiencia alimenticia
        fca_actual = fca(
            alimento_acumulado,
            biomasa_inicial,
            biomasa_actual
        )

        resultados.append({
            "dia": dia,
            "peso_g": peso,
            "poblacion": poblacion,
            "supervivencia_pct": supervivencia,
            "biomasa_kg": biomasa_actual,
            "mortalidad_individuos": mortalidad,
            "alimento_diario_kg": alimento,
            "alimento_acumulado_kg": alimento_acumulado,
            "coste_diario": coste_diario,
            "coste_acumulado": coste_acumulado,
            "fca_acumulado": fca_actual
        })

    return resultados