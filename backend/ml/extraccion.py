"""Adaptador de lectura para el esquema PostgreSQL de PIGMOPROC.
No modifica tablas productivas. Unidades y fechas según el contrato diario.
"""
from datetime import datetime, date, time, timedelta, timezone
from zoneinfo import ZoneInfo
import pandas as pd
from sqlalchemy import text
from .validacion_datos import normalizar


def extraer(empresa, desde, hasta, zona, eventos_completos=False, engine=None):
    z=ZoneInfo(zona)
    desde=date.fromisoformat(str(desde)); hasta=date.fromisoformat(str(hasta))
    if hasta>=datetime.now(z).date() or desde>hasta or (hasta-desde).days>1095:
        raise ValueError('Usar días completos anteriores a hoy y un rango de hasta 1096 días')
    if engine is None:
        from backend.database import engine
    inicio=datetime.combine(desde,time.min,z).astimezone(timezone.utc)
    fin=datetime.combine(hasta+timedelta(days=1),time.min,z).astimezone(timezone.utc)
    args={'empresa':int(empresa),'desde':desde,'hasta':hasta,'inicio':inicio,'fin':fin}
    join=' JOIN piscinas p ON p.id_piscina=c.id_piscina JOIN granjas g ON g.id_granja=p.id_granja '
    filtro=" g.id_empresa=:empresa AND c.estado IN ('activo','finalizado') AND c.fecha_siembra<=:hasta AND (c.fecha_cierre IS NULL OR c.fecha_cierre>=:desde) "
    sql='SELECT c.id_ciclo,c.id_piscina,p.id_granja,c.fecha_siembra,c.fecha_cierre,c.area_siembra_ha,c.poblacion_siembra,c.peso_siembra_mg FROM ciclos_productivos c'+join+' WHERE '+filtro
    tablas={'muestreos':('id_muestreo','peso_promedio_g'), 'supervivencia':('id_supervivencia','poblacion_estimada'), 'alimentacion':('id_alimentacion','cantidad_kg'), 'parametros_agua':('id_parametro','temperatura_c,oxigeno_mg_l,salinidad_ppt,ph'), 'cosechas':('id_cosecha','tipo')}
    filas={}
    # PostgreSQL: lectura repetible y coherente de todas las tablas.
    with engine.connect().execution_options(isolation_level='REPEATABLE READ') as con:
        with con.begin():
            ciclos=con.execute(text(sql),args).mappings().all()
            for c in ciclos:
                for t in pd.date_range(max(desde,c['fecha_siembra']),min(hasta,c['fecha_cierre'] or hasta)):
                    if len(filas)>=200000: raise ValueError('Extracción supera 200.000 días-ciclo; reducir rango')
                    dia=t.date(); filas[(c['id_ciclo'],dia)]={'id_empresa':str(empresa),'id_granja':str(c['id_granja']),'id_piscina':str(c['id_piscina']),'id_ciclo':str(c['id_ciclo']),'fecha':str(dia),'fecha_siembra':str(c['fecha_siembra']),'area_ha':c['area_siembra_ha'],'poblacion_siembra':c['poblacion_siembra'],'peso_siembra_mg':c['peso_siembra_mg'],'peso_g':None,'poblacion_estimada':None,'alimento_kg':None,'cosecha':'ninguna' if eventos_completos and dia!=c['fecha_cierre'] else 'desconocida'}
            for tabla,(pk,cols) in tablas.items():
                query=f'SELECT r.id_ciclo,r.fecha_medicion,r.fecha_registro,{cols} FROM {tabla} r JOIN ciclos_productivos c ON c.id_ciclo=r.id_ciclo'+join+' WHERE '+filtro+' AND r.fecha_medicion>=:inicio AND r.fecha_medicion<:fin AND r.fecha_registro<:fin ORDER BY r.fecha_medicion,r.fecha_registro,r.'+pk
                acumulados={}; tardios=set()
                for r in con.execute(text(query),args).mappings():
                    dia=r['fecha_medicion'].astimezone(z).date(); k=(r['id_ciclo'],dia)
                    if k not in filas: continue
                    f=filas[k]; cierre=datetime.combine(dia+timedelta(days=1),time.min,z)
                    if tabla=='cosechas':
                        if r['tipo']=='final': f['cosecha']='final'
                        elif f['cosecha']!='final': f['cosecha']='parcial'
                        continue
                    # No convertir un dato introducido a posteriori en feature histórica.
                    if r['fecha_registro']>=cierre:
                        tardios.add(k); continue
                    if tabla=='muestreos': f['peso_g']=r['peso_promedio_g']
                    elif tabla=='supervivencia': f['poblacion_estimada']=r['poblacion_estimada']
                    elif tabla=='alimentacion': acumulados.setdefault(k,[]).append(float(r['cantidad_kg']))
                    elif tabla=='parametros_agua':
                        for col in cols.split(','):
                            if r[col] is not None: acumulados.setdefault((k,col),[]).append(float(r[col]))
                if tabla=='alimentacion':
                    for k,v in acumulados.items():
                        if k not in tardios: filas[k]['alimento_kg']=sum(v)
                if tabla=='parametros_agua':
                    for (k,col),v in acumulados.items(): filas[k][col]=sum(v)/len(v)
    # Algunas instalaciones registran final y cierre en días distintos: no fingir continuidad.
    d=pd.DataFrame(filas.values())
    if not d.empty:
        final=d.loc[d.cosecha.eq('final')].groupby('id_ciclo').fecha.min()
        d=d.loc[d.fecha.le(d.id_ciclo.map(final).fillna('9999-12-31'))]
    return normalizar(d,empresa,hasta=str(hasta))
