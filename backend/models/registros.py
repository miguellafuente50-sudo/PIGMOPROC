from datetime import datetime
from decimal import Decimal
from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column
from backend.database import Base


class RegistroCiclo:
    id_ciclo: Mapped[int] = mapped_column(ForeignKey('ciclos_productivos.id_ciclo'), index=True)
    fecha_medicion: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fecha_registro: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    observaciones: Mapped[str | None] = mapped_column(Text)


class ParametroAgua(RegistroCiclo, Base):
    __tablename__ = 'parametros_agua'
    __table_args__ = (
        CheckConstraint('oxigeno_mg_l >= 0 AND salinidad_ppt >= 0 AND ph BETWEEN 0 AND 14', name='ck_agua_rangos'),
        CheckConstraint('temperatura_c IS NOT NULL OR oxigeno_mg_l IS NOT NULL OR salinidad_ppt IS NOT NULL OR ph IS NOT NULL', name='ck_agua_medicion'),
    )
    id_parametro: Mapped[int] = mapped_column(primary_key=True)
    temperatura_c: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    oxigeno_mg_l: Mapped[Decimal | None] = mapped_column(Numeric(8, 3))
    salinidad_ppt: Mapped[Decimal | None] = mapped_column(Numeric(8, 3))
    ph: Mapped[Decimal | None] = mapped_column(Numeric(4, 2))


class Alimentacion(RegistroCiclo, Base):
    __tablename__ = 'alimentacion'
    __table_args__ = (
        CheckConstraint('cantidad_kg >= 0 AND precio_kg >= 0', name='ck_alimentacion_valores'),
    )
    id_alimentacion: Mapped[int] = mapped_column(primary_key=True)
    cantidad_kg: Mapped[Decimal] = mapped_column(Numeric(14, 3))
    producto: Mapped[str | None] = mapped_column(String(150))
    precio_kg: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    moneda: Mapped[str | None] = mapped_column(String(3))
    __table_args__ += (CheckConstraint('(precio_kg IS NULL) = (moneda IS NULL)', name='ck_alimentacion_moneda'),)


class Muestreo(RegistroCiclo, Base):
    __tablename__ = 'muestreos'
    __table_args__ = (
        CheckConstraint('peso_promedio_g > 0 AND numero_muestra > 0', name='ck_muestreo_valores'),
    )
    id_muestreo: Mapped[int] = mapped_column(primary_key=True)
    peso_promedio_g: Mapped[Decimal] = mapped_column(Numeric(10, 4))
    numero_muestra: Mapped[int | None] = mapped_column()
    metodo: Mapped[str | None] = mapped_column(String(150))


class Supervivencia(RegistroCiclo, Base):
    __tablename__ = 'supervivencia'
    __table_args__ = (
        CheckConstraint('supervivencia_fraccion BETWEEN 0 AND 1', name='ck_supervivencia_fraccion'),
        CheckConstraint('poblacion_estimada >= 0', name='ck_supervivencia_poblacion'),
        CheckConstraint('supervivencia_fraccion IS NOT NULL OR poblacion_estimada IS NOT NULL', name='ck_supervivencia_medicion'),
    )
    id_supervivencia: Mapped[int] = mapped_column(primary_key=True)
    supervivencia_fraccion: Mapped[Decimal | None] = mapped_column(Numeric(8, 6))
    poblacion_estimada: Mapped[int | None] = mapped_column(BigInteger)
    metodo: Mapped[str | None] = mapped_column(String(150))


class Cosecha(RegistroCiclo, Base):
    __tablename__ = 'cosechas'
    __table_args__ = (
        CheckConstraint("tipo IN ('parcial', 'final')", name='ck_cosecha_tipo'),
        CheckConstraint('biomasa_kg >= 0 AND peso_promedio_g > 0 AND ingreso_total >= 0', name='ck_cosecha_valores'),
        CheckConstraint('(ingreso_total IS NULL) = (moneda IS NULL)', name='ck_cosecha_moneda'),
        Index('uq_cosecha_final_ciclo', 'id_ciclo', unique=True, postgresql_where=text("tipo = 'final'")),
    )
    id_cosecha: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[str] = mapped_column(String(10))
    biomasa_kg: Mapped[Decimal] = mapped_column(Numeric(14, 3))
    peso_promedio_g: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    ingreso_total: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    moneda: Mapped[str | None] = mapped_column(String(3))
