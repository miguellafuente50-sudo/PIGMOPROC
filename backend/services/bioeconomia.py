from decimal import Decimal


def numero(valor):
    resultado = Decimal(str(valor))

    if not resultado.is_finite() or resultado < 0:
        raise ValueError("El valor debe ser finito y no negativo")

    return resultado


def precio_por_talla(peso_g, tabla_precios):
    peso_g = numero(peso_g)

    precios = []

    for talla_min, talla_max, precio in tabla_precios:

        if numero(talla_min) <= peso_g < numero(talla_max):
            precios.append(numero(precio))

    if len(precios) != 1:
        raise ValueError("No existe un precio único para esta talla")

    return precios[0]


def ingresos_cosecha(biomasa_kg, precio_kg):
    return numero(biomasa_kg) * numero(precio_kg)


def coste_alimentacion(alimento_kg, precio_kg):
    return numero(alimento_kg) * numero(precio_kg)


def coste_total(*costes):
    return sum(
        (numero(coste) for coste in costes),
        Decimal("0")
    )


def beneficio(ingresos, costes):
    return numero(ingresos) - numero(costes)

def coste_produccion_kg(costes, biomasa_kg):
    biomasa_kg = numero(biomasa_kg)

    if biomasa_kg == 0:
        raise ValueError("La biomasa debe ser positiva")

    return numero(costes) / biomasa_kg


def precio_equilibrio(costes, biomasa_kg):
    return coste_produccion_kg(costes, biomasa_kg)


def margen_beneficio(ingresos, costes):
    ingresos = numero(ingresos)

    if ingresos == 0:
        return None

    return beneficio(ingresos, costes) / ingresos * 100


def beneficio_ha_dia(ingresos, costes, area_ha, dias):
    area_ha = numero(area_ha)
    dias = numero(dias)

    if area_ha == 0 or dias == 0:
        raise ValueError("La superficie y los días deben ser positivos")

    return beneficio(ingresos, costes) / (area_ha * dias)

def beneficio_incremental(
    ingresos_hoy,
    ingresos_futuros,
    costes_espera,
    coste_cosecha_hoy=0,
    coste_cosecha_futura=0
):

    valor_hoy = (
        numero(ingresos_hoy)
        - numero(coste_cosecha_hoy)
    )

    valor_futuro = (
        numero(ingresos_futuros)
        - numero(costes_espera)
        - numero(coste_cosecha_futura)
    )

    return valor_futuro - valor_hoy

