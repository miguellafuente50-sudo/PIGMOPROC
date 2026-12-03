"""Crear ciclos productivos y registros de campo."""
from alembic import op

revision = 'a1d20ef6305f'
down_revision = '22e59fb37808'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE TABLE ciclos_productivos (\n\tid_ciclo SERIAL NOT NULL, \n\tid_piscina INTEGER NOT NULL, \n\tfecha_siembra DATE NOT NULL, \n\tfecha_cierre DATE, \n\tpoblacion_siembra BIGINT NOT NULL, \n\tarea_siembra_ha NUMERIC(12, 4) NOT NULL, \n\tpeso_siembra_mg NUMERIC(12, 4), \n\torigen_pl VARCHAR(150), \n\ttalla_objetivo_g NUMERIC(8, 3), \n\testado VARCHAR(20) DEFAULT 'planificado' NOT NULL, \n\tPRIMARY KEY (id_ciclo), \n\tCONSTRAINT ck_ciclo_estado CHECK (estado IN ('planificado', 'activo', 'finalizado', 'cancelado')), \n\tCONSTRAINT ck_ciclo_siembra CHECK (poblacion_siembra > 0 AND area_siembra_ha > 0), \n\tCONSTRAINT ck_ciclo_pesos CHECK (peso_siembra_mg > 0 AND talla_objetivo_g > 0), \n\tCONSTRAINT ck_ciclo_fechas CHECK (fecha_cierre >= fecha_siembra), \n\tCONSTRAINT ck_ciclo_cierre CHECK (estado <> 'finalizado' OR fecha_cierre IS NOT NULL), \n\tCONSTRAINT ck_ciclo_activo CHECK (estado <> 'activo' OR fecha_cierre IS NULL), \n\tFOREIGN KEY(id_piscina) REFERENCES piscinas (id_piscina)\n)")
    op.execute('CREATE INDEX ix_ciclos_productivos_id_piscina ON ciclos_productivos (id_piscina)')
    op.execute("CREATE UNIQUE INDEX uq_ciclo_activo_piscina ON ciclos_productivos (id_piscina) WHERE estado = 'activo'")
    op.execute('CREATE TABLE alimentacion (\n\tid_alimentacion SERIAL NOT NULL, \n\tcantidad_kg NUMERIC(14, 3) NOT NULL, \n\tproducto VARCHAR(150), \n\tprecio_kg NUMERIC(12, 4), \n\tmoneda VARCHAR(3), \n\tid_ciclo INTEGER NOT NULL, \n\tfecha_medicion TIMESTAMP WITH TIME ZONE NOT NULL, \n\tfecha_registro TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tobservaciones TEXT, \n\tPRIMARY KEY (id_alimentacion), \n\tCONSTRAINT ck_alimentacion_valores CHECK (cantidad_kg >= 0 AND precio_kg >= 0), \n\tCONSTRAINT ck_alimentacion_moneda CHECK ((precio_kg IS NULL) = (moneda IS NULL)), \n\tFOREIGN KEY(id_ciclo) REFERENCES ciclos_productivos (id_ciclo)\n)')
    op.execute('CREATE INDEX ix_alimentacion_id_ciclo ON alimentacion (id_ciclo)')
    op.execute("CREATE TABLE cosechas (\n\tid_cosecha SERIAL NOT NULL, \n\ttipo VARCHAR(10) NOT NULL, \n\tbiomasa_kg NUMERIC(14, 3) NOT NULL, \n\tpeso_promedio_g NUMERIC(10, 4), \n\tingreso_total NUMERIC(16, 2), \n\tmoneda VARCHAR(3), \n\tid_ciclo INTEGER NOT NULL, \n\tfecha_medicion TIMESTAMP WITH TIME ZONE NOT NULL, \n\tfecha_registro TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tobservaciones TEXT, \n\tPRIMARY KEY (id_cosecha), \n\tCONSTRAINT ck_cosecha_tipo CHECK (tipo IN ('parcial', 'final')), \n\tCONSTRAINT ck_cosecha_valores CHECK (biomasa_kg >= 0 AND peso_promedio_g > 0 AND ingreso_total >= 0), \n\tCONSTRAINT ck_cosecha_moneda CHECK ((ingreso_total IS NULL) = (moneda IS NULL)), \n\tFOREIGN KEY(id_ciclo) REFERENCES ciclos_productivos (id_ciclo)\n)")
    op.execute('CREATE INDEX ix_cosechas_id_ciclo ON cosechas (id_ciclo)')
    op.execute("CREATE UNIQUE INDEX uq_cosecha_final_ciclo ON cosechas (id_ciclo) WHERE tipo = 'final'")
    op.execute('CREATE TABLE muestreos (\n\tid_muestreo SERIAL NOT NULL, \n\tpeso_promedio_g NUMERIC(10, 4) NOT NULL, \n\tnumero_muestra INTEGER, \n\tmetodo VARCHAR(150), \n\tid_ciclo INTEGER NOT NULL, \n\tfecha_medicion TIMESTAMP WITH TIME ZONE NOT NULL, \n\tfecha_registro TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tobservaciones TEXT, \n\tPRIMARY KEY (id_muestreo), \n\tCONSTRAINT ck_muestreo_valores CHECK (peso_promedio_g > 0 AND numero_muestra > 0), \n\tFOREIGN KEY(id_ciclo) REFERENCES ciclos_productivos (id_ciclo)\n)')
    op.execute('CREATE INDEX ix_muestreos_id_ciclo ON muestreos (id_ciclo)')
    op.execute('CREATE TABLE parametros_agua (\n\tid_parametro SERIAL NOT NULL, \n\ttemperatura_c NUMERIC(6, 2), \n\toxigeno_mg_l NUMERIC(8, 3), \n\tsalinidad_ppt NUMERIC(8, 3), \n\tph NUMERIC(4, 2), \n\tid_ciclo INTEGER NOT NULL, \n\tfecha_medicion TIMESTAMP WITH TIME ZONE NOT NULL, \n\tfecha_registro TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tobservaciones TEXT, \n\tPRIMARY KEY (id_parametro), \n\tCONSTRAINT ck_agua_rangos CHECK (oxigeno_mg_l >= 0 AND salinidad_ppt >= 0 AND ph BETWEEN 0 AND 14), \n\tCONSTRAINT ck_agua_medicion CHECK (temperatura_c IS NOT NULL OR oxigeno_mg_l IS NOT NULL OR salinidad_ppt IS NOT NULL OR ph IS NOT NULL), \n\tFOREIGN KEY(id_ciclo) REFERENCES ciclos_productivos (id_ciclo)\n)')
    op.execute('CREATE INDEX ix_parametros_agua_id_ciclo ON parametros_agua (id_ciclo)')
    op.execute('CREATE TABLE supervivencia (\n\tid_supervivencia SERIAL NOT NULL, \n\tsupervivencia_fraccion NUMERIC(8, 6), \n\tpoblacion_estimada BIGINT, \n\tmetodo VARCHAR(150), \n\tid_ciclo INTEGER NOT NULL, \n\tfecha_medicion TIMESTAMP WITH TIME ZONE NOT NULL, \n\tfecha_registro TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tobservaciones TEXT, \n\tPRIMARY KEY (id_supervivencia), \n\tCONSTRAINT ck_supervivencia_fraccion CHECK (supervivencia_fraccion BETWEEN 0 AND 1), \n\tCONSTRAINT ck_supervivencia_poblacion CHECK (poblacion_estimada >= 0), \n\tCONSTRAINT ck_supervivencia_medicion CHECK (supervivencia_fraccion IS NOT NULL OR poblacion_estimada IS NOT NULL), \n\tFOREIGN KEY(id_ciclo) REFERENCES ciclos_productivos (id_ciclo)\n)')
    op.execute('CREATE INDEX ix_supervivencia_id_ciclo ON supervivencia (id_ciclo)')


def downgrade():
    op.drop_table('supervivencia')
    op.drop_table('parametros_agua')
    op.drop_table('muestreos')
    op.drop_table('cosechas')
    op.drop_table('alimentacion')
    op.drop_table('ciclos_productivos')
