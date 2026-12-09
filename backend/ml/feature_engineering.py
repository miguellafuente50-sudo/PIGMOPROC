import numpy as np
import pandas as pd
from .configuracion import HORIZONTE
from .validacion_datos import IDS

FEATURES=['dias_cultivo','peso_actual_g','peso_anterior_g','adg_anterior','area_ha','poblacion_siembra','peso_siembra_mg','densidad_siembra','poblacion_actual','supervivencia_actual','biomasa_kg','densidad_actual','alimento_7d_kg','alimento_biomasa_7d','temperatura_7d','oxigeno_7d','salinidad_7d','ph_7d','cobertura_agua_7d']
META=IDS+['fecha','fecha_final','grupo_piscina']
AGUA=['temperatura_c','oxigeno_mg_l','salinidad_ppt','ph']


def _ventana(g,t,n=7):
    return g.reindex(pd.date_range(t-pd.Timedelta(days=n-1),t))


def _features(g,t):
    r=g.loc[t]; antes=t-pd.Timedelta(days=7)
    p=r.peso_g; n=r.poblacion_estimada
    w=_ventana(g,t); prev=g.loc[antes,'peso_g'] if antes in g.index else np.nan
    alimento=w.alimento_kg.sum(min_count=7)
    b=n*p/1000
    aguas=[w[c].mean() if w[c].count()>=3 else np.nan for c in AGUA]
    return dict(zip(FEATURES,[(t-r.fecha_siembra).days,p,prev,(p-prev)/7,r.area_ha,r.poblacion_siembra,r.peso_siembra_mg,r.poblacion_siembra/(r.area_ha*10000),n,n/r.poblacion_siembra,b,n/(r.area_ha*10000),alimento,alimento/b if b>0 else np.nan,*aguas,w[AGUA].notna().any(axis=1).sum()/7]))


def construir(d):
    filas=[]
    for _, g in d.groupby(['id_empresa','id_ciclo'],sort=False):
        g=g.set_index('fecha').sort_index()
        for t,r in g.iterrows():
            if pd.isna(r.peso_g) or r.cosecha=='final': continue
            fin=t+pd.Timedelta(days=HORIZONTE)
            if fin not in g.index: continue
            f=g.loc[fin]; futuro=_ventana(g,fin)
            # Todos los días del intervalo deben declarar que no hubo retiros.
            if not futuro.cosecha.eq('ninguna').fillna(False).all() or futuro.cosecha.isna().any(): continue
            # No usar peso/población de un día de raleo como estado inicial ambiguo.
            if r.cosecha!='ninguna': continue
            x=_features(g,t)
            crecimiento=f.peso_g-r.peso_g if pd.notna(f.peso_g) else np.nan
            ni,nf=r.poblacion_estimada,f.poblacion_estimada
            mort=1-(nf/ni)**(1/7) if pd.notna(ni) and pd.notna(nf) and 0<nf<=ni else np.nan
            alim=futuro.alimento_kg.sum(min_count=7) if pd.notna(ni) and ni>0 else np.nan
            filas.append({**{k:r[k] for k in IDS},'fecha':t,'fecha_final':fin,'grupo_piscina':str(r.id_empresa)+'|'+str(r.id_piscina),**x,'incremento_peso_g':crecimiento,'mortalidad_diaria_estimada':mort,'alimento_futuro_kg':alim})
    return pd.DataFrame(filas,columns=META+FEATURES+['incremento_peso_g','mortalidad_diaria_estimada','alimento_futuro_kg'])


def estado(d,ciclo,fecha=None):
    g=d.loc[d.id_ciclo.eq(str(ciclo))].set_index('fecha').sort_index()
    if g.empty: raise ValueError('Ciclo no encontrado')
    t=pd.Timestamp(fecha) if fecha else g.index.max()
    if t not in g.index: raise ValueError('No hay registro en la fecha solicitada')
    g=g.loc[:t]
    r=g.loc[t]
    if r.cosecha!='ninguna' or pd.isna(r.peso_g) or r.poblacion_estimada==0: raise ValueError('Se requiere peso actual y estado activo sin cosecha en la fecha')
    return t, _features(g,t)
