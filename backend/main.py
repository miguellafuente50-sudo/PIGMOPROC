from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from backend.database import get_db


app = FastAPI(
    title="AquaML",
    description="Sistema de gestión y optimización acuícola",
    version="0.1.0"
)


@app.get("/")
def inicio():
    return {
        "aplicacion": "AquaML",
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