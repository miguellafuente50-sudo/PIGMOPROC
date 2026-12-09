from dataclasses import asdict
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from .configuracion import OBJETIVOS,VERSION_FEATURES,HORIZONTE
from .datasets import preparar
from .feature_engineering import FEATURES
from .pipelines import candidatos
from .evaluacion import metricas,limitar


def entrenar(intervalos,objetivo,politica):
    a,b,folds,corte=preparar(intervalos,objetivo,politica)
    y=OBJETIVOS[objetivo]
    modelos=candidatos(); cv={}
    for nombre,m in modelos.items():
        p=np.full(len(a),np.nan)
        for i,j in folds:
            candidato=clone(m).fit(a.iloc[i][FEATURES],a.iloc[i][y])
            p[j]=limitar(candidato.predict(a.iloc[j][FEATURES]),objetivo)
        cv[nombre]=metricas(a[y],p,a.grupo_piscina,objetivo)
    ganador=min((n for n in modelos if n!='baseline'),key=lambda n:cv[n]['mae_piscina'])
    ref=clone(modelos['baseline']).fit(a[FEATURES],a[y]); m=clone(modelos[ganador]).fit(a[FEATURES],a[y])
    test={n:metricas(b[y],limitar(model.predict(b[FEATURES]),objetivo),b.grupo_piscina,objetivo) for n,model in [('baseline',ref),(ganador,m)]}
    def mejora(x):
        base=x['baseline']['mae_piscina']; return 1-x[ganador]['mae_piscina']/base if base>0 else None
    mc,mt=mejora(cv),mejora(test)
    motivos=[]
    if mc is None or mc<politica.mejora_minima: motivos.append('Mejora CV insuficiente')
    if mt is None or mt<politica.mejora_minima: motivos.append('Mejora test insuficiente')
    if politica.max_mae is None: motivos.append('Falta umbral absoluto MAE definido por responsable')
    elif test[ganador]['mae_piscina']>politica.max_mae: motivos.append('MAE test supera umbral absoluto')
    # Soporte simple: variables presentes en entrenamiento, rangos de edad/peso.
    presentes=[c for c in FEATURES if a[c].notna().any()]
    soporte={c:[float(a[c].min()),float(a[c].max())] for c in ['dias_cultivo','peso_actual_g']}
    meta={'objetivo':objetivo,'algoritmo':ganador,'version_features':VERSION_FEATURES,'horizonte_dias':HORIZONTE,'features':FEATURES,'sklearn':sklearn.__version__,'cv':cv,'test':test,'mejora_cv':mc,'mejora_test':mt,'politica':asdict(politica),'apto_revision':not motivos,'motivos':motivos,'corte_temporal':corte,'n_train':len(a),'n_test':len(b),'piscinas_train':int(a.grupo_piscina.nunique()),'piscinas_test':int(b.grupo_piscina.nunique()),'soporte':soporte,'features_presentes':presentes,'grupos_train':sorted(a.grupo_piscina.unique().tolist()),'grupos_test':sorted(b.grupo_piscina.unique().tolist()),'advertencia':'CV agrupada; test posterior y piscinas disjuntas; no validación externa. Mortalidad aparente y alimento suministrado, no dosis óptima.'}
    return m,meta
