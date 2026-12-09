import argparse
import json
import logging
import time
from .configuracion import Politica
from .registro_modelos import Registro
from .feature_engineering import construir
from .entrenamiento import entrenar


def ejecutar_uno(reg):
    t=reg.tomar()
    if t is None: return False
    try:
        d=reg.cargar_dataset(t['empresa'],t['dataset'])
        m,meta=entrenar(construir(d),t['objetivo'],Politica(**json.loads(t['politica'])))
        reg.guardar_modelo(t,m,meta)
        logging.info('Trabajo %s completado',t['id'])
    except Exception as e:
        logging.exception('Trabajo %s fallido',t['id']); reg.fallo(t['id'],str(e) if isinstance(e,ValueError) else 'Error interno; revisar logs')
    return True


def main():
    p=argparse.ArgumentParser(); p.add_argument('--once',action='store_true'); p.add_argument('--recuperar',action='store_true',help='Sólo con TODOS los workers detenidos'); a=p.parse_args()
    logging.basicConfig(level=logging.INFO); reg=Registro()
    if a.recuperar:
        from .registro_modelos import ahora
        with reg.db() as c:
            n=c.execute("UPDATE trabajos SET estado='fallido',actualizado=?,error='Interrumpido; reintentar explícitamente' WHERE estado='ejecutando'",(ahora(),)).rowcount
        print(f'Trabajos recuperados: {n}'); return
    if a.once: ejecutar_uno(reg); return
    while True:
        if not ejecutar_uno(reg): time.sleep(2)

if __name__=='__main__': main()
