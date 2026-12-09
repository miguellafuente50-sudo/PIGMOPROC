from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from .configuracion import SEED


def candidatos():
    def pipe(modelo,escala=False):
        pasos=[('imputacion',SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True))]
        if escala: pasos.append(('escala',StandardScaler()))
        return Pipeline(pasos+[('modelo',modelo)])
    return {'baseline':DummyRegressor(strategy='median'), 'ridge':pipe(Ridge(alpha=10),True),'random_forest':pipe(RandomForestRegressor(n_estimators=200,max_depth=5,min_samples_leaf=8,n_jobs=1,random_state=SEED)),'gradient_boosting':pipe(GradientBoostingRegressor(n_estimators=100,max_depth=2,min_samples_leaf=8,learning_rate=.03,loss='huber',random_state=SEED))}
