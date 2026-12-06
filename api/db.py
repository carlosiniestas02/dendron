import os
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

DEFAULT_DATABASE_URL = "postgresql+psycopg://dendron:dendron_password@localhost:5432/dendron"


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)


engine = create_engine(get_database_url(), future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


class FincaModel(Base):
    __tablename__ = "fincas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    crs_original: Mapped[str] = mapped_column(String(50), nullable=False)
    superficie_ha: Mapped[float] = mapped_column(Float, nullable=False)
    parcelas: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    capas: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    finca_geojson: Mapped[dict] = mapped_column(JSON, nullable=False)
    parcelas_geojson: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()