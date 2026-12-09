from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from backend.database import get_db
from backend.ml.api import router as ml_router


app = FastAPI(
    title="PIGMOPROC",
    description="Sistema inteligente de gestión y optimización acuícola",
    version="0.2.0"
)


# Integración del módulo de Machine Learning
app.include_router(ml_router)


@app.get("/")
def inicio():
    return {
        "aplicacion": "PIGMOPROC",
        "estado": "activo"
    }


@app.get("/health")
def estado():
    return {"status": "ok"}


@app.get("/health/database")
def estado_database(db: Session = Depends(get_db)):

    try:
        version = db.execute(
            text("SELECT version()")
        ).scalar()

        postgis = db.execute(
            text("SELECT PostGIS_Version()")
        ).scalar()

        return {
            "estado": "conectado",
            "postgresql": version,
            "postgis": postgis
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Base de datos no disponible"
        )