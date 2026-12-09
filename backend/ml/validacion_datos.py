import numpy as np
import pandas as pd

IDS = ['id_empresa','id_granja','id_piscina','id_ciclo']
FIJAS = ['fecha_siembra','area_ha','poblacion_siembra','peso_siembra_mg']
NUMERICAS = ['area_ha','poblacion_siembra','peso_siembra_mg','peso_g','poblacion_estimada','alimento_kg','temperatura_c','oxigeno_mg_l','salinidad_ppt','ph']
OBLIGATORIAS = IDS + ['fecha','fecha_siembra','area_ha','poblacion_siembra','peso_g','poblacion_estimada','alimento_kg','cosecha']
OPCIONALES = ['peso_siembra_mg','temperatura_c','oxigeno_mg_l','salinidad_ppt','ph']
COLUMNAS = OBLIGATORIAS + OPCIONALES


def normalizar(tabla, empresa=None, hasta=None):
    if tabla.empty:
        raise ValueError('Dataset vacío')
    if tabla.columns.duplicated().any():
        raise ValueError('Columnas duplicadas')
    faltan = set(OBLIGATORIAS)-set(tabla.columns)
    if faltan:
        raise ValueError('Faltan columnas: '+', '.join(sorted(faltan)))
    d=tabla.copy()
    for c in OPCIONALES:
        if c not in d: d[c]=np.nan
    d=d[COLUMNAS].copy()
    for c in IDS:
        s=d[c].astype('string').str.strip()
        if s.isna().any() or not s.str.fullmatch(r'[A-Za-z0-9_-]{1,100}').fillna(False).all():
            raise ValueError(f'Identificador inválido: {c}')
        d[c]=s
    if empresa is not None and not d.id_empresa.eq(str(empresa)).all():
        raise ValueError('Dataset de otra empresa')
    for c in ['fecha','fecha_siembra']:
        s=d[c].astype('string')
        if not s.str.fullmatch(r'\d{4}-\d{2}-\d{2}').fillna(False).all():
            raise ValueError(f'Fecha inválida en {c}: usar YYYY-MM-DD')
        d[c]=pd.to_datetime(s,format='%Y-%m-%d',errors='raise')
    if (d.fecha<d.fecha_siembra).any(): raise ValueError('Registro anterior a siembra')
    limite=pd.Timestamp(hasta or pd.Timestamp.now(tz='UTC').date())
    if (d.fecha>limite).any(): raise ValueError('Registro posterior al corte')
    for c in NUMERICAS:
        s=d[c].replace(r'^\s*$',np.nan,regex=True)
        d[c]=pd.to_numeric(s,errors='raise').astype(float)
        if np.isinf(d[c]).any(): raise ValueError(f'Valor no finito: {c}')
    for c in ['area_ha','poblacion_siembra']:
        if d[c].isna().any() or (d[c]<=0).any(): raise ValueError(f'{c} obligatorio y positivo')
    for c in ['peso_g','peso_siembra_mg']:
        if (d[c]<=0).any(): raise ValueError(f'{c}: positivo o vacío')
    for c in ['poblacion_estimada','alimento_kg','oxigeno_mg_l','salinidad_ppt']:
        if (d[c]<0).any(): raise ValueError(f'{c}: negativo')
    for c in ['poblacion_siembra','poblacion_estimada']:
        s=d[c].dropna()
        if ((s%1)!=0).any() or (s>2**53-1).any(): raise ValueError(f'{c}: entero representable')
    if (d.poblacion_estimada>d.poblacion_siembra).any(): raise ValueError('Población superior a siembra; revisar traslados o estimación')
    if ((d.ph<0)|(d.ph>14)).any(): raise ValueError('pH fuera de rango')
    d['cosecha']=d.cosecha.astype('string').str.strip().str.lower()
    if not d.cosecha.isin(['ninguna','parcial','final','desconocida']).all(): raise ValueError('cosecha inválida: ninguna/parcial/final/desconocida')
    if d.duplicated(['id_empresa','id_ciclo','fecha']).any(): raise ValueError('Día duplicado en un ciclo')
    for c in ['id_granja','id_piscina']+FIJAS:
        if d.groupby(['id_empresa','id_ciclo'])[c].nunique(dropna=False).gt(1).any(): raise ValueError(f'{c} cambia dentro de ciclo')
    if d.groupby(['id_empresa','id_piscina']).id_granja.nunique().gt(1).any(): raise ValueError('Piscina asociada a varias granjas')
    d=d.sort_values(IDS+['fecha']).reset_index(drop=True)
    for _,g in d.groupby(['id_empresa','id_ciclo'],sort=False):
        finales=g.loc[g.cosecha.eq('final'),'fecha']
        if len(finales)>1 or (len(finales) and g.fecha.max()>finales.iloc[0]): raise ValueError('Registros posteriores a cosecha final')
    return d


def calidad(d):
    return {'filas':len(d),'piscinas':int(d[['id_empresa','id_piscina']].drop_duplicates().shape[0]),'ciclos':int(d[['id_empresa','id_ciclo']].drop_duplicates().shape[0]),'fecha_min':str(d.fecha.min().date()),'fecha_max':str(d.fecha.max().date()),'nulos_pct':{c:round(float(d[c].isna().mean()*100),2) for c in NUMERICAS},'eventos_desconocidos':int(d.cosecha.eq('desconocida').sum())}
