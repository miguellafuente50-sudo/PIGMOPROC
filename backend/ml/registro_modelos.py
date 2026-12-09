"""Registro local persistente. Sólo artefactos generados por este trabajador."""
import hashlib
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import joblib
import pandas as pd
from .configuracion import raiz, OBJETIVOS
from .validacion_datos import normalizar


def ahora(): return datetime.now(timezone.utc).isoformat()

def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def identificador(s):
    if not isinstance(s,str) or len(s)!=32 or any(c not in '0123456789abcdef' for c in s): raise ValueError('Identificador inválido')
    return s


class Registro:
    def __init__(self, base=None):
        self.base=Path(base or raiz()).resolve(); self.base.mkdir(parents=True,exist_ok=True)
        for p in ['datasets','modelos']: (self.base/p).mkdir(exist_ok=True)
        with self.db() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS datasets(id TEXT PRIMARY KEY,empresa TEXT NOT NULL,sha TEXT NOT NULL,creado TEXT NOT NULL,origen TEXT NOT NULL,UNIQUE(empresa,sha));
            CREATE TABLE IF NOT EXISTS trabajos(id TEXT PRIMARY KEY,empresa TEXT NOT NULL,dataset TEXT NOT NULL REFERENCES datasets(id),objetivo TEXT NOT NULL,estado TEXT NOT NULL,creado TEXT NOT NULL,actualizado TEXT NOT NULL,error TEXT,modelo TEXT,politica TEXT NOT NULL, UNIQUE(empresa,dataset,objetivo,politica));
            CREATE TABLE IF NOT EXISTS modelos(id TEXT PRIMARY KEY,empresa TEXT NOT NULL,dataset TEXT NOT NULL REFERENCES datasets(id),objetivo TEXT NOT NULL,estado TEXT NOT NULL,creado TEXT NOT NULL,sha TEXT NOT NULL,meta TEXT NOT NULL,revision TEXT);
            CREATE UNIQUE INDEX IF NOT EXISTS activo_unico ON modelos(empresa,objetivo) WHERE estado='activo';
            ''')
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.base/'registro.sqlite3',timeout=30)
        c.row_factory=sqlite3.Row
        try:
            c.execute('PRAGMA foreign_keys=ON'); c.execute('PRAGMA busy_timeout=30000'); c.execute('PRAGMA journal_mode=WAL')
            yield c; c.commit()
        except BaseException:
            c.rollback(); raise
        finally: c.close()
    def dataset(self,empresa,d,origen='csv'):
        d=normalizar(d,empresa)
        # CSV canónico, identidad de contenido; nunca confiar en el nombre del archivo subido.
        contenido=d.to_csv(index=False,date_format='%Y-%m-%d',lineterminator='\n').encode('utf-8')
        digest=hashlib.sha256(contenido).hexdigest(); i=uuid.uuid4().hex
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            previo=c.execute('SELECT id FROM datasets WHERE empresa=? AND sha=?',(str(empresa),digest)).fetchone()
            if previo: return previo['id']
            path=self.base/'datasets'/f'{i}.csv'
            tmp=path.with_suffix('.tmp'); tmp.write_bytes(contenido); os.replace(tmp,path)
            c.execute('INSERT INTO datasets VALUES(?,?,?,?,?)',(i,str(empresa),digest,ahora(),origen))
        return i
    def cargar_dataset(self,empresa,i):
        identificador(i)
        with self.db() as c: r=c.execute('SELECT * FROM datasets WHERE id=? AND empresa=?',(i,str(empresa))).fetchone()
        if r is None: raise LookupError('Dataset no encontrado')
        path=self.base/'datasets'/f'{i}.csv'
        if sha(path)!=r['sha']: raise ValueError('Dataset alterado')
        return normalizar(pd.read_csv(path,dtype={k:'string' for k in ['id_empresa','id_granja','id_piscina','id_ciclo']}),empresa)
    def listar_datasets(self,empresa):
        with self.db() as c: return [dict(r) for r in c.execute('SELECT * FROM datasets WHERE empresa=? ORDER BY creado DESC',(str(empresa),))]
    def solicitar(self,empresa,dataset,objetivo,politica):
        from dataclasses import asdict
        identificador(dataset); politica.validar()
        if objetivo not in OBJETIVOS: raise ValueError('Objetivo inválido')
        p=json.dumps(asdict(politica),sort_keys=True); i=uuid.uuid4().hex
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            if not c.execute('SELECT 1 FROM datasets WHERE empresa=? AND id=?',(str(empresa),dataset)).fetchone(): raise LookupError('Dataset no encontrado')
            previo=c.execute('SELECT id FROM trabajos WHERE empresa=? AND dataset=? AND objetivo=? AND politica=?',(str(empresa),dataset,objetivo,p)).fetchone()
            if previo: return previo['id']
            c.execute('INSERT INTO trabajos VALUES(?,?,?,?,?,?,?,?,?,?)',(i,str(empresa),dataset,objetivo,'pendiente',ahora(),ahora(),None,None,p))
        return i
    def trabajo(self,empresa,i):
        identificador(i)
        with self.db() as c: r=c.execute('SELECT * FROM trabajos WHERE empresa=? AND id=?',(str(empresa),i)).fetchone()
        if not r: raise LookupError('Trabajo no encontrado')
        return dict(r)
    def tomar(self):
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            r=c.execute("SELECT * FROM trabajos WHERE estado='pendiente' ORDER BY creado LIMIT 1").fetchone()
            if not r: return None
            c.execute("UPDATE trabajos SET estado='ejecutando',actualizado=? WHERE id=?",(ahora(),r['id']))
            return dict(r)
    def fallo(self,i,error):
        with self.db() as c: c.execute("UPDATE trabajos SET estado='fallido',actualizado=?,error=? WHERE id=? AND estado='ejecutando'",(ahora(),str(error)[:1500],i))
    def reintentar(self,empresa,i):
        identificador(i)
        with self.db() as c:
            r=c.execute("UPDATE trabajos SET estado='pendiente',actualizado=?,error=NULL WHERE empresa=? AND id=? AND estado='fallido'",(ahora(),str(empresa),i))
            if r.rowcount!=1: raise ValueError('Sólo se reintentan trabajos fallidos')
    def guardar_modelo(self,trabajo,modelo,meta):
        i=uuid.uuid4().hex; path=self.base/'modelos'/f'{i}.joblib'; tmp=path.with_suffix('.tmp')
        joblib.dump(modelo,tmp,compress=3); os.replace(tmp,path); digest=sha(path)
        estado='candidato' if meta['apto_revision'] else 'rechazado'
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            r=c.execute("UPDATE trabajos SET estado='completado',actualizado=?,modelo=? WHERE id=? AND estado='ejecutando'",(ahora(),i,trabajo['id']))
            if r.rowcount!=1: raise ValueError('Trabajo ya no ejecutable')
            c.execute('INSERT INTO modelos VALUES(?,?,?,?,?,?,?,?,?)',(i,trabajo['empresa'],trabajo['dataset'],trabajo['objetivo'],estado,ahora(),digest,json.dumps(meta,allow_nan=False),None))
        return i
    @staticmethod
    def _modelo(r):
        if not r: raise LookupError('Modelo no encontrado')
        d=dict(r); d['meta']=json.loads(d['meta']); return d
    def modelos(self,empresa):
        with self.db() as c: return [self._modelo(r) for r in c.execute('SELECT * FROM modelos WHERE empresa=? ORDER BY creado DESC',(str(empresa),))]
    def modelo(self,empresa,i):
        identificador(i)
        with self.db() as c: return self._modelo(c.execute('SELECT * FROM modelos WHERE empresa=? AND id=?',(str(empresa),i)).fetchone())
    def activar(self,empresa,i,revision):
        identificador(i)
        if len(revision.strip())<20: raise ValueError('Documentar revisión independiente y aceptación de riesgo (mínimo 20 caracteres)')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            r=self._modelo(c.execute('SELECT * FROM modelos WHERE empresa=? AND id=?',(str(empresa),i)).fetchone())
            if r['estado'] not in ('candidato','retirado') or not r['meta']['apto_revision']: raise ValueError('Modelo no elegible para activación')
            # Comprobar compatibilidad antes de retirar el anterior.
            self.cargar_artefacto(r)
            c.execute("UPDATE modelos SET estado='retirado' WHERE empresa=? AND objetivo=? AND estado='activo'",(str(empresa),r['objetivo']))
            c.execute("UPDATE modelos SET estado='activo',revision=? WHERE id=?",(revision.strip(),i))
    def retirar(self,empresa,i):
        identificador(i)
        with self.db() as c:
            r=c.execute("UPDATE modelos SET estado='retirado' WHERE empresa=? AND id=? AND estado='activo'",(str(empresa),i))
            if r.rowcount!=1: raise ValueError('Modelo activo no encontrado')
    def activo(self,empresa,objetivo):
        with self.db() as c: r=c.execute("SELECT * FROM modelos WHERE empresa=? AND objetivo=? AND estado='activo'",(str(empresa),objetivo)).fetchone()
        return self._modelo(r) if r else None
    def cargar_artefacto(self,r):
        import sklearn
        from .configuracion import VERSION_FEATURES
        from .feature_engineering import FEATURES
        if r['meta']['sklearn']!=sklearn.__version__ or r['meta']['version_features']!=VERSION_FEATURES or r['meta']['features']!=FEATURES: raise ValueError('Versión incompatible; reentrenar')
        path=self.base/'modelos'/f"{identificador(r['id'])}.joblib"
        if sha(path)!=r['sha']: raise ValueError('Artefacto alterado')
        return joblib.load(path) # exclusivamente artefactos del directorio privado, nunca uploads
