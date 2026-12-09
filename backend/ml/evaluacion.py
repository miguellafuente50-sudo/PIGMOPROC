import numpy as np
import pandas as pd
from .configuracion import TOLERANCIAS


def limitar(p,objetivo):
    p=np.asarray(p,dtype=float)
    if not np.isfinite(p).all(): raise ValueError('Predicción no finita')
    if objetivo=='mortalidad': return np.clip(p,0,1)
    if objetivo=='alimentacion': return np.maximum(p,0)
    return p  # crecimiento negativo observado es posible


def metricas(y,p,g,objetivo):
    y,p=np.asarray(y,dtype=float),np.asarray(p,dtype=float)
    e=p-y; a=np.abs(e); den=np.abs(y).sum(); sst=((y-y.mean())**2).sum()
    return {'mae':float(a.mean()),'rmse':float(np.sqrt((e**2).mean())), 'mae_piscina':float(pd.DataFrame({'g':np.asarray(g),'a':a}).groupby('g').a.mean().mean()),'sesgo':float(e.mean()),'r2':float(1-(e**2).sum()/sst) if sst>0 else None,'wape_pct':float(100*a.sum()/den) if den>0 else None,'accuracy_tolerancia_pct':float(100*(a<=TOLERANCIAS[objetivo]).mean()),'tolerancia':TOLERANCIAS[objetivo]}
