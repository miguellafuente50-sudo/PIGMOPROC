import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pandas as pd
from backend.ml.validacion_datos import normalizar
from backend.ml.feature_engineering import construir, estado, FEATURES
from backend.ml.configuracion import Politica
from backend.ml.datasets import preparar
from backend.ml.registro_modelos import Registro
from backend.ml.worker import ejecutar_uno
from backend.ml.inferencia import predecir
from backend.ml.integracion import proyectar_7d
from backend.ml.entrenamiento import entrenar
from backend.ml.evaluacion import metricas

PLANTILLA=Path(__file__).resolve().parents[1]/'ejemplos_ml'/'plantilla_diaria.csv'

def ejemplo(): return pd.read_csv(PLANTILLA)

def sintetico():
    # Datos artificiales sólo para comprobar ejecución técnica, jamás para producción.
    filas=[]
    for i in range(10):
        for dia in range(140):
            fecha=pd.Timestamp('2025-01-01')+pd.Timedelta(days=dia)
            filas.append(dict(id_empresa='1',id_granja='1',id_piscina=str(i),id_ciclo=str(i),fecha=str(fecha.date()),fecha_siembra='2025-01-01',area_ha=2+i/5,poblacion_siembra=100000,peso_siembra_mg=2,peso_g=1+(0.05+.02*i)*dia if dia%7==0 else None,poblacion_estimada=round(100000*(1-.001*(1+i/10))**dia) if dia%7==0 else None,alimento_kg=10+i*3+dia*.2,cosecha='ninguna',temperatura_c=25+i/3,oxigeno_mg_l=5,salinidad_ppt=15,ph=7.8))
    return normalizar(pd.DataFrame(filas),'1')

POLITICA=Politica(min_intervalos=100,min_piscinas=8,min_ciclos=8,min_train=40,min_test=8,min_piscinas_test=2,mejora_minima=.0,max_mae=None)

class TestDatos(unittest.TestCase):
    def test_objetivos(self):
        z=construir(normalizar(ejemplo(),'1')); self.assertEqual(len(z),1); r=z.iloc[0]
        self.assertAlmostEqual(r.incremento_peso_g,1.1); self.assertAlmostEqual(r.alimento_futuro_kg,445)
        self.assertAlmostEqual(r.mortalidad_diaria_estimada,1-(415000/420000)**(1/7))
    def test_sin_fuga(self):
        a=ejemplo(); b=a.copy(); b.loc[7,'peso_g']=9; b.loc[7,'alimento_kg']=999
        x=construir(normalizar(a,'1')); y=construir(normalizar(b,'1'))
        pd.testing.assert_frame_equal(x[FEATURES],y[FEATURES])
    def test_ausencia_no_es_cero(self):
        a=ejemplo(); a.loc[3,'alimento_kg']=np.nan
        self.assertTrue(pd.isna(construir(normalizar(a)).iloc[0].alimento_futuro_kg))
    def test_eventos(self):
        for evento in ('desconocida','parcial'):
            a=ejemplo(); a.loc[3,'cosecha']=evento; self.assertTrue(construir(normalizar(a)).empty)
    def test_desaparicion(self):
        a=ejemplo(); a.loc[7,'poblacion_estimada']=0
        self.assertTrue(pd.isna(construir(normalizar(a)).iloc[0].mortalidad_diaria_estimada))
    def test_duplicado(self):
        with self.assertRaises(ValueError): normalizar(pd.concat([ejemplo(),ejemplo()]))
    def test_empresa(self):
        with self.assertRaises(ValueError): normalizar(ejemplo(),'2')
    def test_fecha_invalida(self):
        a=ejemplo(); a.loc[0,'fecha']='01/01/2025'
        with self.assertRaises(ValueError): normalizar(a)
    def test_estado(self):
        t,x=estado(normalizar(ejemplo()),'1','2025-01-08'); self.assertEqual(x['peso_actual_g'],5.3); self.assertAlmostEqual(x['adg_anterior'],1.1/7)
    def test_metricas_constante(self):
        m=metricas([1,1],[1,1],['a','b'],'crecimiento'); self.assertIsNone(m['r2']); self.assertEqual(m['accuracy_tolerancia_pct'],100)

class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.d=sintetico(); cls.z=construir(cls.d)
    def test_split(self):
        a,b,folds,_=preparar(self.z,'crecimiento',POLITICA)
        self.assertTrue(set(a.grupo_piscina).isdisjoint(b.grupo_piscina)); self.assertLess(a.fecha_final.max(),b.fecha.min())
        for i,j in folds: self.assertTrue(set(a.iloc[i].grupo_piscina).isdisjoint(a.iloc[j].grupo_piscina))
    def test_datos_insuficientes(self):
        with self.assertRaises(ValueError): preparar(self.z,'crecimiento',Politica())
    def test_tres_entrenamientos(self):
        for objetivo in ('crecimiento','mortalidad','alimentacion'):
            m,meta=entrenar(self.z,objetivo,POLITICA); self.assertFalse(meta['apto_revision']); self.assertIn('baseline',meta['test']); self.assertTrue(np.isfinite(m.predict(self.z.iloc[:2][FEATURES])).all())
    def test_registro_worker_y_rechazo(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Registro(tmp); i=r.dataset('1',self.d); self.assertEqual(i,r.dataset('1',self.d)); j=r.solicitar('1',i,'crecimiento',POLITICA)
            self.assertEqual(j,r.solicitar('1',i,'crecimiento',POLITICA)); self.assertTrue(ejecutar_uno(r)); t=r.trabajo('1',j); self.assertEqual(t['estado'],'completado'); model=r.modelo('1',t['modelo']); self.assertEqual(model['estado'],'rechazado')
            with self.assertRaises(ValueError): r.activar('1',model['id'],'Revisión de prueba sin aprobación real')
            self.assertEqual(predecir(r,'1','crecimiento',i,'1')['estado'],'SIN_MODELO_ACTIVO')
            with self.assertRaises(LookupError): r.cargar_dataset('2',i)
    def test_registro_activacion_y_prediccion(self):
        # Se simula una aprobación administrativa para probar el flujo, no una aprobación real.
        with tempfile.TemporaryDirectory() as tmp:
            r=Registro(tmp); i=r.dataset('1',self.d); r.solicitar('1',i,'crecimiento',POLITICA); t=r.tomar(); m,meta=entrenar(self.z,'crecimiento',POLITICA); meta['apto_revision']=True
            model=r.guardar_modelo(t,m,meta); r.activar('1',model,'Sólo aprobación simulada en test unitario')
            pred=predecir(r,'1','crecimiento',i,'1','2025-02-05'); self.assertEqual(pred['estado'],'OK'); self.assertEqual(pred['horizonte_dias'],7)
            r.retirar('1',model); self.assertEqual(predecir(r,'1','crecimiento',i,'1')['estado'],'SIN_MODELO_ACTIVO')
    def test_proyeccion_manual(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Registro(tmp); i=r.dataset('1',ejemplo()); p=proyectar_7d(r,'1',i,'1',escenarios={'crecimiento':1,'mortalidad':.001,'alimentacion':500}); self.assertEqual(p['estado'],'ESCENARIO'); self.assertAlmostEqual(p['biomasa_futura_kg'],415000*.999**7*6.3/1000)

class TestAPI(unittest.TestCase):
    def test_api(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from backend.ml.api import router
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'PIGML_DIR':tmp,'PIGML_EMPRESA':'1','PIGML_TOKEN':'x'*40}):
            app=FastAPI(); app.include_router(router); c=TestClient(app); h={'Authorization':'Bearer '+'x'*40}
            self.assertEqual(c.get('/ml/datasets').status_code,401)
            q=c.post('/ml/datasets/csv',headers=h,files={'archivo':('x.csv',PLANTILLA.read_bytes(),'text/csv')}); self.assertEqual(q.status_code,201,q.text); i=q.json()['dataset_id']
            self.assertEqual(c.get(f'/ml/datasets/{i}/calidad',headers=h).json()['objetivos']['crecimiento']['entrenable'],False)
            self.assertEqual(c.post('/ml/predecir/crecimiento',headers=h,json={'dataset_id':i,'id_ciclo':'1'}).json()['estado'],'SIN_MODELO_ACTIVO')
            self.assertEqual(c.post('/ml/entrenar/crecimiento',headers=h,json={'dataset_id':i}).status_code,202)
