"""Puente hacia simulacion.py/bioeconomia.py: sólo un horizonte de siete días."""
import math
import pandas as pd
from .feature_engineering import estado
from .inferencia import predecir
from .configuracion import OBJETIVOS


def proyectar_7d(reg,empresa,dataset,ciclo,fecha=None,escenarios=None):
    escenarios=escenarios or {}
    if set(escenarios)-set(OBJETIVOS): raise ValueError('Escenario desconocido')
    t,x=estado(reg.cargar_dataset(empresa,dataset),ciclo,fecha)
    if pd.isna(x['poblacion_actual']) or x['poblacion_actual']<=0: raise ValueError('Se requiere población estimada positiva')
    resultados={}; valores={}
    for nombre in OBJETIVOS:
        if nombre in escenarios:
            v=float(escenarios[nombre]);
            if not math.isfinite(v) or (nombre=='mortalidad' and not 0<=v<=1) or (nombre=='alimentacion' and v<0): raise ValueError('Escenario inválido: '+nombre)
            resultados[nombre]={'estado':'ESCENARIO_MANUAL','prediccion':v}; valores[nombre]=v
        else:
            p=predecir(reg,empresa,nombre,dataset,ciclo,str(t.date())); resultados[nombre]=p
            if p['estado']=='OK': valores[nombre]=p['prediccion']
    respuesta={'estado':'INCOMPLETO','horizonte_dias':7,'fecha':str(t.date()),'fecha_objetivo':str((t+pd.Timedelta(days=7)).date()),'componentes':resultados,'advertencia':'Proyección condicional sin cosechas intermedias; no es una recomendación de cosecha ni una ración óptima.'}
    if len(valores)!=3: return respuesta
    peso=x['peso_actual_g']+valores['crecimiento']; poblacion=x['poblacion_actual']*(1-valores['mortalidad'])**7
    if peso<=0: raise ValueError('Peso futuro no positivo')
    respuesta.update({'estado':'ESCENARIO' if escenarios else 'OK','peso_actual_g':float(x['peso_actual_g']),'poblacion_actual':float(x['poblacion_actual']),'biomasa_actual_kg':float(x['biomasa_kg']),'peso_futuro_g':float(peso),'poblacion_futura_estimada':float(poblacion),'biomasa_futura_kg':float(poblacion*peso/1000),'alimento_7d_kg':valores['alimentacion']})
    return respuesta
