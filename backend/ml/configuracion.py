from dataclasses import dataclass
from pathlib import Path
import os
import math

VERSION_FEATURES = 'diario_v1'
HORIZONTE = 7
SEED = 42
OBJETIVOS = {'crecimiento': 'incremento_peso_g', 'mortalidad': 'mortalidad_diaria_estimada', 'alimentacion': 'alimento_futuro_kg'}
TOLERANCIAS = {'crecimiento': 0.5, 'mortalidad': 0.005, 'alimentacion': 100.0}

@dataclass(frozen=True)
class Politica:
    min_intervalos: int = 500
    min_piscinas: int = 30
    min_ciclos: int = 50
    min_train: int = 200
    min_test: int = 50
    min_piscinas_test: int = 6
    mejora_minima: float = 0.10
    max_mae: float | None = None  # unidad del target; sin umbral no hay aprobación

    @classmethod
    def entorno(cls, objetivo):
        if objetivo not in OBJETIVOS:
            raise ValueError('Objetivo desconocido')
        campos = {k: int(os.getenv('PIGML_'+k.upper(), str(getattr(cls(), k)))) for k in ('min_intervalos','min_piscinas','min_ciclos','min_train','min_test','min_piscinas_test')}
        umbral = os.getenv('PIGML_MAX_MAE_'+objetivo.upper())
        p = cls(**campos, mejora_minima=float(os.getenv('PIGML_MEJORA_MINIMA','0.10')), max_mae=float(umbral) if umbral else None)
        p.validar()
        return p

    def validar(self):
        if any(getattr(self,k)<1 for k in ('min_intervalos','min_piscinas','min_ciclos','min_train','min_test','min_piscinas_test')) or not 0 <= self.mejora_minima < 1:
            raise ValueError('Política inválida')
        if self.max_mae is not None and (not math.isfinite(self.max_mae) or self.max_mae<=0):
            raise ValueError('max_mae debe ser positivo y finito')


def raiz():
    return Path(os.getenv('PIGML_DIR','artifacts/ml')).resolve()
