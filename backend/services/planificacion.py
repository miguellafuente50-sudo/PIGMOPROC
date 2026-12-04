from decimal import Decimal

from backend.services.indicadores import biomasa

from backend.services.simulacion import (
    peso_futuro,
    poblacion_futura,
    alimento_diario
)

from backend.services.bioeconomia import (
    numero,
    precio_por_talla
)


def simular_desde_siembra(poblacion_siembra, peso_siembra_mg, etapas):

    poblacion = float(numero(poblacion_siembra))
    peso = float(numero(peso_siembra_mg)) / 1000

    if poblacion <= 0 or not poblacion.is_integer() or peso <= 0 or not etapas:
        raise ValueError("Siembra o etapas incorrectas")

    dia = 0
    alimento_acumulado = 0.0
    biomasa_actual = biomasa(poblacion, peso)

    resultados = [{
        "dia": 0,
        "etapa": "Siembra",
        "peso_g": peso,
        "poblacion": poblacion,
        "supervivencia_pct": 100.0,
        "biomasa_kg": biomasa_actual,
        "alimento_acumulado_kg": 0.0
    }]

    for nombre, duracion, adg, mortalidad, tasa in etapas:

        if type(duracion) is not int or duracion <= 0:
            raise ValueError("Duración de etapa incorrecta")

        adg, mortalidad, tasa = [
            float(numero(v)) for v in (adg, mortalidad, tasa)
        ]

        if mortalidad > 1 or tasa > 1:
            raise ValueError("Las tasas deben estar entre 0 y 1")

        for _ in range(duracion):

            dia += 1

            peso = peso_futuro(peso, adg)

            poblacion = poblacion_futura(
                poblacion,
                mortalidad
            )

            biomasa_nueva = biomasa(poblacion, peso)

            alimento = alimento_diario(
                biomasa_actual,
                biomasa_nueva,
                tasa
            )

            alimento_acumulado += alimento
            biomasa_actual = biomasa_nueva

            resultados.append({
                "dia": dia,
                "etapa": nombre,
                "peso_g": peso,
                "poblacion": poblacion,
                "supervivencia_pct": poblacion / float(poblacion_siembra) * 100,
                "biomasa_kg": biomasa_actual,
                "alimento_acumulado_kg": alimento_acumulado
            })

    return resultados

def evaluar_planificacion(
    simulacion,
    tabla_precios,
    area_ha,
    poblacion_siembra,
    precio_millar_pl,
    precio_alimento,
    coste_operativo_diario,
    coste_preparacion=0,
    coste_cosecha_fijo=0,
    coste_cosecha_kg=0,
    dias_preparacion=0,
    dias_minimos=1,
    talla_minima_g=0
):

    area = numero(area_ha)

    if area == 0 or numero(poblacion_siembra) == 0:
        raise ValueError("Superficie y población deben ser positivas")

    if type(dias_minimos) is not int or dias_minimos < 1:
        raise ValueError("Duración mínima incorrecta")

    if type(dias_preparacion) is not int or dias_preparacion < 0:
        raise ValueError("Días de preparación incorrectos")

    coste_siembra = (
        numero(poblacion_siembra) / 1000
        * numero(precio_millar_pl)
    )

    inicial = coste_siembra + numero(coste_preparacion)

    precio_alimento = numero(precio_alimento)
    coste_operativo_diario = numero(coste_operativo_diario)
    coste_cosecha_fijo = numero(coste_cosecha_fijo)
    coste_cosecha_kg = numero(coste_cosecha_kg)
    talla_minima_g = numero(talla_minima_g)

    precios = sorted(
        tuple(numero(v) for v in tramo)
        for tramo in tabla_precios
    )

    if not precios:
        raise ValueError("La tabla de precios está vacía")

    for i, (minimo, maximo, precio) in enumerate(precios):

        if minimo >= maximo or (
            i > 0 and minimo < precios[i - 1][1]
        ):
            raise ValueError("Tramos de precios incorrectos o solapados")

    alternativas = []

    for estado in simulacion:

        dia = estado["dia"]
        peso = numero(round(estado["peso_g"], 10))
        cantidad = numero(estado["biomasa_kg"])

        if dia < dias_minimos or peso < talla_minima_g or cantidad == 0:
            continue

        if not any(a <= peso < b for a, b, _ in precios):
            continue

        precio = precio_por_talla(peso, precios)

        ingresos = cantidad * precio

        alimento = (
            numero(estado["alimento_acumulado_kg"])
            * precio_alimento
        )

        operacion = dia * coste_operativo_diario

        cosecha = (
            coste_cosecha_fijo
            + cantidad * coste_cosecha_kg
        )

        costes = inicial + alimento + operacion + cosecha

        beneficio = ingresos - costes

        dias_ocupacion = dia + dias_preparacion

        alternativas.append({
            **estado,
            "precio_venta_kg": precio,
            "ingresos": ingresos,
            "coste_siembra": coste_siembra,
            "coste_preparacion": numero(coste_preparacion),
            "coste_alimento": alimento,
            "coste_operativo": operacion,
            "coste_cosecha": cosecha,
            "costes_totales": costes,
            "beneficio_ciclo": beneficio,
            "dias_ocupacion": dias_ocupacion,
            "beneficio_ha_dia": beneficio / (area * dias_ocupacion),
            "beneficio_ha_anio": beneficio * 365 / (area * dias_ocupacion)
        })

    return alternativas

def optimizar_planificacion(
    alternativas,
    criterio="beneficio_ha_anio"
):

    if criterio not in ("beneficio_ciclo", "beneficio_ha_anio"):
        raise ValueError("Criterio de optimización incorrecto")

    if not alternativas:

        return {
            "decision": "REVISAR",
            "criterio": criterio,
            "motivo": "No existen fechas de cosecha comercialmente viables",
            "mejor_alternativa": None
        }

    mejor = max(
        alternativas,
        key=lambda x: (x[criterio], -x["dia"])
    )

    return {
        "decision": (
            "SEMBRAR"
            if mejor["beneficio_ciclo"] > 0
            else "NO_SEMBRAR"
        ),
        "criterio": criterio,
        "mejor_alternativa": mejor
    }

