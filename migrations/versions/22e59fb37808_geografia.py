"""Crear granjas y piscinas geográficas."""
from alembic import op

revision = '22e59fb37808'
down_revision = '086c696fc56e'
branch_labels = None
depends_on = None


def upgrade():
    op.execute('''CREATE TABLE granjas (
        id_granja SERIAL PRIMARY KEY,
        id_empresa INTEGER NOT NULL REFERENCES empresas(id_empresa),
        nombre VARCHAR(150) NOT NULL,
        ubicacion VARCHAR(250),
        area_registrada_ha NUMERIC(12,4),
        perimetro geometry(MULTIPOLYGON,4326),
        activo BOOLEAN NOT NULL,
        CONSTRAINT uq_granja_empresa_nombre UNIQUE(id_empresa, nombre),
        CONSTRAINT ck_granja_area CHECK(area_registrada_ha > 0),
        CONSTRAINT ck_granja_perimetro CHECK(ST_IsValid(perimetro) AND NOT ST_IsEmpty(perimetro))
    )''')
    op.execute('CREATE INDEX ix_granjas_id_empresa ON granjas(id_empresa)')
    op.execute('CREATE INDEX idx_granjas_perimetro ON granjas USING gist(perimetro)')
    op.execute('''CREATE TABLE piscinas (
        id_piscina SERIAL PRIMARY KEY,
        id_granja INTEGER NOT NULL REFERENCES granjas(id_granja),
        codigo VARCHAR(50) NOT NULL,
        area_registrada_ha NUMERIC(12,4),
        profundidad_m NUMERIC(6,2),
        tipo_cultivo VARCHAR(100),
        perimetro geometry(POLYGON,4326),
        activo BOOLEAN NOT NULL,
        CONSTRAINT uq_piscina_granja_codigo UNIQUE(id_granja, codigo),
        CONSTRAINT ck_piscina_area CHECK(area_registrada_ha > 0),
        CONSTRAINT ck_piscina_profundidad CHECK(profundidad_m > 0),
        CONSTRAINT ck_piscina_perimetro CHECK(ST_IsValid(perimetro) AND NOT ST_IsEmpty(perimetro))
    )''')
    op.execute('CREATE INDEX ix_piscinas_id_granja ON piscinas(id_granja)')
    op.execute('CREATE INDEX idx_piscinas_perimetro ON piscinas USING gist(perimetro)')


def downgrade():
    op.drop_table('piscinas')
    op.drop_table('granjas')
