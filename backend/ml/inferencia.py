import math
import pandas as pd
from .configuracion import OBJETIVOS,HORIZONTE
from .feature_engineering import FEATURES,estado
from .evaluacion import limitar


def predecir(reg,empresa,objetivo,dataset,ciclo,fecha=None):
    if objetivo not in OBJETIVOS: raise ValueError('Objetivo inválido')
    m=reg.activo(empresa,objetivo)
    if not m: return {'estado':'SIN_MODELO_ACTIVO','objetivo':objetivo,'mensaje':'Utilizar escenarios explícitos; no hay predicción ML disponible.'}
    t,x=estado(reg.cargar_dataset(empresa,dataset),ciclo,fecha)
    if objetivo in ('mortalidad','alimentacion') and (pd.isna(x['poblacion_actual']) or x['poblacion_actual']<=0): raise ValueError('Se requiere población estimada positiva')
    for c,(lo,hi) in m['meta']['soporte'].items():
        if not lo<=x[c]<=hi: return {'estado':'FUERA_DE_DOMINIO','objetivo':objetivo,'variable':c,'rango':[lo,hi],'valor':float(x[c])}
    disponibles=m['meta']['features_presentes']; n=sum(pd.notna(x[c]) for c in disponibles)
    if n < math.ceil(.6*len(disponibles)): return {'estado':'DATOS_INSUFICIENTES','objetivo':objetivo,'features_disponibles':n,'features_entrenadas':len(disponibles)}
    p=float(limitar(reg.cargar_artefacto(m).predict(pd.DataFrame([x],columns=FEATURES)),objetivo)[0])
    if objetivo=='crecimiento' and x['peso_actual_g']+p<=0: return {'estado':'PREDICCION_INCOHERENTE','objetivo':objetivo}
    salida={'estado':'OK','modelo_id':m['id'],'dataset_id':dataset,'id_ciclo':str(ciclo),'objetivo':objetivo,'fecha':str(t.date()),'fecha_objetivo':str((t+pd.Timedelta(days=HORIZONTE)).date()),'horizonte_dias':HORIZONTE,'prediccion':p,'unidad':{'crecimiento':'g/7d','mortalidad':'fraccion/dia','alimentacion':'kg/7d'}[objetivo],'advertencia':'Estimación experimental, no garantía. Supone ausencia de futuras retiradas. No extrapolar recursivamente sin validar.'}
    if objetivo=='crecimiento': salida['peso_futuro_g']=float(x['peso_actual_g']+p)
    if objetivo=='mortalidad': salida['poblacion_futura_estimada']=float(x['poblacion_actual']*(1-p)**7)
    if objetivo=='alimentacion': salida['advertencia']+=' Predice alimento suministrado histórico, no una dosis óptima.'
    return salida
