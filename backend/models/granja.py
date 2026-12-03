from decimal import Decimal
from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from geoalchemy2 import Geometry
from geoalchemy2.elements import WKBElement
from backend.database import Base


class Granja(Base):
    __tablename__ = 'granjas'
    __table_args__ = (
        UniqueConstraint('id_empresa', 'nombre', name='uq_granja_empresa_nombre'),
        CheckConstraint('area_registrada_ha > 0', name='ck_granja_area'),
        CheckConstraint('ST_IsValid(perimetro) AND NOT ST_IsEmpty(perimetro)', name='ck_granja_perimetro'),
    )

    id_granja: Mapped[int] = mapped_column(primary_key=True)
    id_empresa: Mapped[int] = mapped_column(ForeignKey('empresas.id_empresa'), index=True)
    nombre: Mapped[str] = mapped_column(String(150))
    ubicacion: Mapped[str | None] = mapped_column(String(250))
    area_registrada_ha: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    perimetro: Mapped[WKBElement | None] = mapped_column(Geometry('MULTIPOLYGON', srid=4326, spatial_index=True))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
