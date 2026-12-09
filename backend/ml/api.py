"""Router administrativo de una empresa. No exponer sin autenticación/TLS."""
import io
import os
import secrets
from datetime import date
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel, Field
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .configuracion import Politica, OBJETIVOS
from .registro_modelos import Registro
from .validacion_datos import normalizar, calidad, IDS
from .feature_engineering import construir
from .datasets import preparar
from .inferencia import predecir


seguridad = HTTPBearer(auto_error=False)

def empresa_autorizada(authorization: HTTPAuthorizationCredentials | None=Depends(seguridad)):
    token=os.getenv('PIGML_TOKEN',''); empresa=os.getenv('PIGML_EMPRESA','')
    if len(token)<32 or not empresa.isdecimal() or int(empresa)<1: raise HTTPException(503,'Configurar PIGML_TOKEN y PIGML_EMPRESA en servidor')
    if not authorization or not secrets.compare_digest(authorization.credentials.encode(),token.encode()): raise HTTPException(401,'No autorizado',headers={'WWW-Authenticate':'Bearer'})
    return str(int(empresa))

router=APIRouter(prefix='/ml',tags=['Machine Learning'])


def llamada(fn,*a,**kw):
    try: return fn(*a,**kw)
    except LookupError as e: raise HTTPException(404,str(e)) from e
    except (ValueError,TypeError) as e: raise HTTPException(422,str(e)) from e

class Extraccion(BaseModel):
    desde: date
    hasta: date
    zona: str=Field(min_length=1,max_length=100)
    eventos_completos: bool=False

class Entrenamiento(BaseModel):
    dataset_id: str

class Activacion(BaseModel):
    revision: str=Field(min_length=20,max_length=2000)

class Prediccion(BaseModel):
    dataset_id: str
    id_ciclo: str
    fecha: date | None=None

@router.post('/datasets/csv',status_code=201)
def importar(archivo: UploadFile=File(...),empresa: str=Depends(empresa_autorizada)):
    limite=20*1024*1024
    contenido=archivo.file.read(limite+1)
    if len(contenido)>limite: raise HTTPException(413,'CSV supera 20 MiB')
    def procesar():
        d=normalizar(pd.read_csv(io.BytesIO(contenido),dtype={c:'string' for c in IDS}),empresa)
        if len(d)>200000: raise ValueError('Máximo 200.000 días-ciclo')
        return {'dataset_id':Registro().dataset(empresa,d),'calidad':calidad(d),'mensaje':'Snapshot ML; no modifica registros productivos'}
    return llamada(procesar)

@router.post('/datasets/postgres',status_code=201)
def importar_db(p:Extraccion,empresa:str=Depends(empresa_autorizada)):
    from zoneinfo import ZoneInfoNotFoundError
    from .extraccion import extraer
    def procesar():
        try: d=extraer(empresa,p.desde,p.hasta,p.zona,p.eventos_completos)
        except ZoneInfoNotFoundError as e: raise ValueError('Zona IANA inválida') from e
        return {'dataset_id':Registro().dataset(empresa,d,'postgres'),'calidad':calidad(d)}
    return llamada(procesar)

@router.get('/datasets')
def datasets(empresa:str=Depends(empresa_autorizada)): return Registro().listar_datasets(empresa)

@router.get('/datasets/{i}/calidad')
def calidad_dataset(i:str,empresa:str=Depends(empresa_autorizada)):
    def ejecutar():
        d=Registro().cargar_dataset(empresa,i); z=construir(d); result={}
        for objetivo,c in OBJETIVOS.items():
            v=z.loc[z[c].notna()]
            info={'intervalos':len(v),'piscinas':int(v.grupo_piscina.nunique()),'ciclos':int(v.id_ciclo.nunique())}
            try:
                a,b,_,corte=preparar(z,objetivo,Politica.entorno(objetivo)); info.update({'entrenable':True,'train':len(a),'test':len(b),'corte':corte})
            except ValueError as e: info.update({'entrenable':False,'motivo':str(e)})
            result[objetivo]=info
        return {'calidad':calidad(d),'objetivos':result}
    return llamada(ejecutar)

@router.post('/entrenar/{objetivo}',status_code=202)
def entrenar_api(objetivo:str,p:Entrenamiento,empresa:str=Depends(empresa_autorizada)):
    def ejecutar():
        i=Registro().solicitar(empresa,p.dataset_id,objetivo,Politica.entorno(objetivo)); return {'trabajo_id':i,'mensaje':'Consultar estado; ejecutar el worker independiente'}
    return llamada(ejecutar)

@router.get('/entrenamientos/{i}')
def trabajo(i:str,empresa:str=Depends(empresa_autorizada)): return llamada(Registro().trabajo,empresa,i)

@router.post('/entrenamientos/{i}/reintentar',status_code=202)
def reintentar(i:str,empresa:str=Depends(empresa_autorizada)):
    llamada(Registro().reintentar,empresa,i); return {'estado':'pendiente'}

@router.get('/modelos')
def modelos(empresa:str=Depends(empresa_autorizada)): return Registro().modelos(empresa)

@router.get('/modelos/{i}/metricas')
def metricas(i:str,empresa:str=Depends(empresa_autorizada)): return llamada(Registro().modelo,empresa,i)

@router.post('/modelos/{i}/activar')
def activar(i:str,p:Activacion,empresa:str=Depends(empresa_autorizada)):
    llamada(Registro().activar,empresa,i,p.revision); return {'estado':'activo'}

@router.post('/modelos/{i}/retirar')
def retirar(i:str,empresa:str=Depends(empresa_autorizada)):
    llamada(Registro().retirar,empresa,i); return {'estado':'retirado'}

@router.post('/predecir/{objetivo}')
def prediccion(objetivo:str,p:Prediccion,empresa:str=Depends(empresa_autorizada)):
    return llamada(predecir,Registro(),empresa,objetivo,p.dataset_id,p.id_ciclo,str(p.fecha) if p.fecha else None)

class Proyeccion(Prediccion):
    escenarios: dict[str,float] = Field(default_factory=dict)

@router.post('/proyeccion/7d')
def proyeccion(p:Proyeccion,empresa:str=Depends(empresa_autorizada)):
    from .integracion import proyectar_7d
    return llamada(proyectar_7d,Registro(),empresa,p.dataset_id,p.id_ciclo,str(p.fecha) if p.fecha else None,p.escenarios)
