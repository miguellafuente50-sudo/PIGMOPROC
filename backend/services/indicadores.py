import math


def densidad_siembra(poblacion_siembra, area_ha):
    if area_ha <= 0 or poblacion_siembra < 0:
        raise ValueError("Población o superficie incorrecta")

    return poblacion_siembra / (area_ha * 10000)


def supervivencia(poblacion_siembra, poblacion_actual,
                  individuos_retirados=0):

    if poblacion_siembra <= 0:
        raise ValueError("La población sembrada debe ser positiva")

    if poblacion_actual < 0 or individuos_retirados < 0:
        raise ValueError("La población no puede ser negativa")

    poblacion_superviviente = poblacion_actual + individuos_retirados

    return poblacion_superviviente / poblacion_siembra * 100

def biomasa(poblacion_actual, peso_promedio_g):
    if poblacion_actual < 0 or peso_promedio_g < 0:
        raise ValueError("Población o peso incorrecto")

    return poblacion_actual * peso_promedio_g / 1000


def rendimiento(biomasa_kg, area_ha):
    if area_ha <= 0 or biomasa_kg < 0:
        raise ValueError("Biomasa o superficie incorrecta")

    return biomasa_kg / area_ha

def crecimiento(peso_actual_g, peso_anterior_g):
    return peso_actual_g - peso_anterior_g


def adg(peso_actual_g, peso_anterior_g, dias):
    if dias <= 0:
        raise ValueError("Los días deben ser positivos")

    return (peso_actual_g - peso_anterior_g) / dias


def sgr(peso_actual_g, peso_anterior_g, dias):
    if peso_actual_g <= 0 or peso_anterior_g <= 0 or dias <= 0:
        raise ValueError("Los pesos y días deben ser positivos")

    return (
        (math.log(peso_actual_g) - math.log(peso_anterior_g))
        / dias
    ) * 100

def fca(alimento_kg, biomasa_inicial_kg,
        biomasa_final_kg, raleo_kg=0):

    if min(alimento_kg, biomasa_inicial_kg,
           biomasa_final_kg, raleo_kg) < 0:
        raise ValueError("Los valores no pueden ser negativos")

    ganancia_biomasa = (
        biomasa_final_kg
        + raleo_kg
        - biomasa_inicial_kg
    )

    if ganancia_biomasa <= 0:
        return None

    return alimento_kg / ganancia_biomasa


def coste_alimentacion(alimento_kg, precio_kg):
    if alimento_kg < 0 or precio_kg < 0:
        raise ValueError("Alimento o precio incorrecto")

    return alimento_kg * precio_kg

    
def talla_comercial_kg(peso_promedio_g):
    if peso_promedio_g <= 0:
        raise ValueError("El peso debe ser positivo")

    return 1000 / peso_promedio_g


def talla_comercial_libra(peso_promedio_g):
    if peso_promedio_g <= 0:
        raise ValueError("El peso debe ser positivo")

    return 453.59237 / peso_promedio_g

