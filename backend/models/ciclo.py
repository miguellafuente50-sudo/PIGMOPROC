from datetime import date
from decimal import Decimal
from sqlalchemy import BigInteger, CheckConstraint, Date, ForeignKey, Index, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column
from backend.database import Base


class CicloProductivo(Base):
    __tablename__ = 'ciclos_productivos'
    __table_args__ = (
        CheckConstraint("estado IN ('planificado', 'activo', 'finalizado', 'cancelado')", name='ck_ciclo_estado'),
        CheckConstraint('poblacion_siembra > 0 AND area_siembra_ha > 0', name='ck_ciclo_siembra'),
        CheckConstraint('peso_siembra_mg > 0 AND talla_objetivo_g > 0', name='ck_ciclo_pesos'),
        CheckConstraint('fecha_cierre >= fecha_siembra', name='ck_ciclo_fechas'),
        CheckConstraint("estado <> 'finalizado' OR fecha_cierre IS NOT NULL", name='ck_ciclo_cierre'),
        CheckConstraint("estado <> 'activo' OR fecha_cierre IS NULL", name='ck_ciclo_activo'),
        Index('uq_ciclo_activo_piscina', 'id_piscina', unique=True, postgresql_where=text("estado = 'activo'")),
    )

    id_ciclo: Mapped[int] = mapped_column(primary_key=True)
    id_piscina: Mapped[int] = mapped_column(ForeignKey('piscinas.id_piscina'), index=True)
    fecha_siembra: Mapped[date] = mapped_column(Date)
    fecha_cierre: Mapped[date | None] = mapped_column(Date)
    poblacion_siembra: Mapped[int] = mapped_column(BigInteger)
    area_siembra_ha: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    peso_siembra_mg: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    origen_pl: Mapped[str | None] = mapped_column(String(150))
    talla_objetivo_g: Mapped[Decimal | None] = mapped_column(Numeric(8, 3))
    estado: Mapped[str] = mapped_column(String(20), default='planificado', server_default='planificado')
