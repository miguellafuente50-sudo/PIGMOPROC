import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold
from .configuracion import OBJETIVOS, SEED


def preparar(intervalos, objetivo, politica):
    politica.validar()
    y=OBJETIVOS[objetivo]
    d=intervalos.loc[intervalos[y].notna()].sort_values(['fecha','grupo_piscina']).reset_index(drop=True)
    if len(d)<politica.min_intervalos or d.grupo_piscina.nunique()<politica.min_piscinas or d.id_ciclo.nunique()<politica.min_ciclos:
        raise ValueError(f'Datos insuficientes para {objetivo}: {len(d)} intervalos, {d.grupo_piscina.nunique()} piscinas, {d.id_ciclo.nunique()} ciclos')
    fechas=sorted(d.fecha.unique()); corte=pd.Timestamp(fechas[int(.7*(len(fechas)-1))])
    # Elegir grupos test de entre los que tienen observaciones en el periodo reciente.
    recientes=d.loc[d.fecha.ge(corte),'grupo_piscina'].drop_duplicates().sort_values().to_numpy()
    n=max(politica.min_piscinas_test,int(np.ceil(d.grupo_piscina.nunique()*.2)))
    if len(recientes)<n or d.grupo_piscina.nunique()<=n: raise ValueError('No hay suficientes piscinas recientes para test temporal y agrupado')
    grupos_test=set(np.random.default_rng(SEED).choice(recientes,size=n,replace=False))
    a=d.loc[~d.grupo_piscina.isin(grupos_test)&d.fecha_final.lt(corte)].reset_index(drop=True)
    b=d.loc[d.grupo_piscina.isin(grupos_test)&d.fecha.ge(corte)].reset_index(drop=True)
    if len(a)<politica.min_train or len(b)<politica.min_test or a.grupo_piscina.nunique()<5 or b.grupo_piscina.nunique()<politica.min_piscinas_test: raise ValueError(f'Partición temporal insuficiente: train={len(a)}, test={len(b)}')
    assert set(a.grupo_piscina).isdisjoint(b.grupo_piscina) and a.fecha_final.max()<b.fecha.min()
    folds=list(GroupKFold(n_splits=5).split(a,groups=a.grupo_piscina))
    return a,b,folds,str(corte.date())
