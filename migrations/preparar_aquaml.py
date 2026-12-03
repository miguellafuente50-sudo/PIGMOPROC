"""Añade revisiones ya escritas al historial local, sin aplicar cambios a la BD."""
from pathlib import Path
from uuid import uuid4

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from backend.database import Base, engine
from backend import models  # registra las tablas en Base.metadata


ROOT = Path(__file__).resolve().parents[1]
CONFIG = Config(str(ROOT / 'alembic.ini'))
SCRIPTS = ScriptDirectory.from_config(CONFIG)
GRUPOS = [
    ('geografia', ('granjas', 'piscinas')),
    ('productivo', ('ciclos_productivos', 'parametros_agua', 'alimentacion',
                    'muestreos', 'supervivencia', 'cosechas')),
]


def comprobar_columnas(inspector, tabla):
    reales = {c['name'] for c in inspector.get_columns(tabla)}
    esperadas = set(Base.metadata.tables[tabla].columns.keys())
    faltantes = esperadas - reales
    if faltantes:
        raise SystemExit(f'Tabla {tabla} incompatible: faltan {sorted(faltantes)}. Revisar antes de continuar.')


def main():
    heads = SCRIPTS.get_heads()
    if len(heads) != 1:
        raise SystemExit('Se necesita una única revisión inicial de Alembic (empresas).')
    anterior = heads[0]
    pendientes = []
    with engine.connect() as conn:
        actuales = MigrationContext.configure(conn).get_current_heads()
        if set(actuales) != set(heads):
            raise SystemExit('Hay revisiones pendientes o divergentes. Revisa alembic current y heads antes de continuar.')
        if not conn.execute(text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname='postgis')")).scalar_one():
            raise SystemExit('PostGIS no está habilitado en esta base de datos.')
        inspector = inspect(conn)
        tablas = set(inspector.get_table_names())
        if 'empresas' not in tablas:
            raise SystemExit('Falta la tabla empresas. Aplica la migración inicial existente.')
        comprobar_columnas(inspector, 'empresas')
        for nombre, grupo in GRUPOS:
            presentes = tablas.intersection(grupo)
            if presentes == set(grupo):
                for tabla in grupo:
                    comprobar_columnas(inspector, tabla)
                print(f'{nombre}: tablas existentes; no se recrean.')
            elif presentes:
                raise SystemExit(f'{nombre}: creación parcial detectada ({sorted(presentes)}). No se modifica nada.')
            else:
                pendientes.append(nombre)
    versiones = ROOT / 'migrations' / 'versions'
    versiones.mkdir(exist_ok=True)
    archivos = []
    for nombre in pendientes:
        revision = uuid4().hex[:12]
        plantilla = (ROOT / 'migrations' / 'plantillas' / f'{nombre}.py.in').read_text(encoding='utf-8')
        contenido = plantilla.replace('@REVISION@', repr(revision)).replace('@ANTERIOR@', repr(anterior))
        compile(contenido, nombre, 'exec')
        archivos.append((versiones / f'{revision}_{nombre}.py', contenido))
        anterior = revision
    for ruta, contenido in archivos:
        with ruta.open('x', encoding='utf-8') as archivo:
            archivo.write(contenido)
        print('Revisión preparada:', ruta.name)
    if not archivos:
        print('No hay nuevas revisiones que preparar.')
    else:
        print('Revisa las revisiones y ejecuta alembic upgrade head. No se ha modificado la base de datos.')


if __name__ == '__main__':
    main()
