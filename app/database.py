from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

# Используем абсолютный путь внутри контейнера
# 4 слэша для абсолютного пути в sqlite: sqlite:////app/repair_db.sqlite
SQLALCHEMY_DATABASE_URL = "sqlite:////app/repair_db.sqlite"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, 
    connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()