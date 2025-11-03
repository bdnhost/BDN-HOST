from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


# Base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass


# Database instance - will be initialized in app.py
db = SQLAlchemy(model_class=Base)
