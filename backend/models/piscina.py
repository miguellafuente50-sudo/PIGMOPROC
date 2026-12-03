from decimal import Decimal
from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from geoalchemy2 import Geometry
from geoalchemy2.elements import WKBElement
from backend.database import Base


class Piscina(Base):
    __tablename__ = 'piscinas'
    __table_args__ = (
        UniqueConstraint('id_granja', 'codigo', name='uq_piscina_granja_codigo'),
        CheckConstraint('area_registrada_ha > 0', name='ck_piscina_area'),
        CheckConstraint('profundidad_m > 0', name='ck_piscina_profundidad'),
        CheckConstraint('ST_IsValid(perimetro) AND NOT ST_IsEmpty(perimetro)', name='ck_piscina_perimetro'),
    )

    id_piscina: Mapped[int] = mapped_column(primary_key=True)
    id_granja: Mapped[int] = mapped_column(ForeignKey('granjas.id_granja'), index=True)
    codigo: Mapped[str] = mapped_column(String(50))
    area_registrada_ha: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    profundidad_m: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    tipo_cultivo: Mapped[str | None] = mapped_column(String(100))
    perimetro: Mapped[WKBElement | None] = mapped_column(Geometry('POLYGON', srid=4326, spatial_index=True))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
