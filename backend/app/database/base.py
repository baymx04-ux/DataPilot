"""SQLAlchemy declarative base for all DataPilot models."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all ORM models.

    UUID primary keys are used consistently across all MVP entities.
    """
