from backend.services.bioeconomia import (
    numero,
    precio_por_talla,
    ingresos_cosecha
)


def evaluar_alternativas(
    simulacion,
    tabla_precios,
    coste_cosecha_fijo=0,
    coste_cosecha_kg=0,
    dias_maximos=None
):

    alternativas = []

    for estado in simulacion:

        dia = estado["dia"]

        if dias_maximos is not None and dia > dias_maximos:
            continue

        peso = round(estado["peso_g"], 10)
        biomasa = numero(estado["biomasa_kg"])
        costes = numero(estado["coste_acumulado"])

        try:
            precio = precio_por_talla(peso, tabla_precios)

        except ValueError as error:
            alternativas.append({
                **estado,
                "viable": False,
                "motivo": str(error)
            })
            continue

        ingresos = ingresos_cosecha(biomasa, precio)

        coste_cosecha = (
            numero(coste_cosecha_fijo)
            + biomasa * numero(coste_cosecha_kg)
        )

        valor_neto = ingresos - costes - coste_cosecha

        alternativas.append({
            **estado,
            "precio_venta_kg": precio,
            "ingresos": ingresos,
            "coste_cosecha": coste_cosecha,
            "valor_neto": valor_neto,
            "viable": True
        })

    return alternativas


def optimizar_cosecha(
    alternativas,
    beneficio_minimo=0
):

    beneficio_minimo = numero(beneficio_minimo)

    viables = [
        fila for fila in alternativas
        if fila["viable"]
    ]

    hoy = next(
        (fila for fila in viables if fila["dia"] == 0),
        None
    )

    if hoy is None:
        raise ValueError(
            "No se puede valorar la cosecha actual. "
            "Revisa la tabla de precios."
        )

    mejor = max(
        viables,
        key=lambda fila: (
            fila["valor_neto"],
            -fila["dia"]
        )
    )

    beneficio_potencial = (
        mejor["valor_neto"] - hoy["valor_neto"]
    )

    if (
        mejor["dia"] > 0
        and beneficio_potencial > 0
        and beneficio_potencial >= beneficio_minimo
    ):
        decision = "CONTINUAR"
        seleccionada = mejor

    else:
        decision = "COSECHAR"
        seleccionada = hoy

    return {
        "decision": decision,
        "dias_recomendados": seleccionada["dia"],
        "peso_objetivo_g": seleccionada["peso_g"],
        "biomasa_esperada_kg": seleccionada["biomasa_kg"],
        "poblacion_esperada": seleccionada["poblacion"],
        "ingresos_esperados": seleccionada["ingresos"],
        "costes_adicionales": seleccionada["coste_acumulado"],
        "valor_neto_actual": hoy["valor_neto"],
        "valor_neto_recomendado": seleccionada["valor_neto"],
        "beneficio_incremental": (
            seleccionada["valor_neto"] - hoy["valor_neto"]
        ),
        "beneficio_potencial_maximo": beneficio_potencial
    }
    