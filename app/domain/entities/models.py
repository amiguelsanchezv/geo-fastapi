from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Enum
from sqlalchemy.ext.declarative import declarative_base
from geoalchemy2 import Geometry
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
import enum

Base = declarative_base()

class RegisterStatus(enum.Enum):
    INITIAL = "initial"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class BaseFeaturesTable:
    id = Column(Integer, primary_key=True)
    properties = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(String)
    updated_by = Column(String)
    status = Column(Enum(RegisterStatus, name='registerstatus', create_type=False), default=RegisterStatus.PENDING)
    is_initial_load = Column(Boolean, default=False)

class Wires(Base, BaseFeaturesTable):
    __tablename__ = 'wires'
    geom = Column(Geometry('LINESTRING', srid=4326))
    distance_meters = Column(Float)

class Chambers(Base, BaseFeaturesTable):
    __tablename__ = 'chambers'
    geom = Column(Geometry('POINT', srid=4326))

class Centrals(Base, BaseFeaturesTable):
    __tablename__ = 'centrals'
    geom = Column(Geometry('POINT', srid=4326))

class Splices(Base, BaseFeaturesTable):
    __tablename__ = 'splices'
    geom = Column(Geometry('POINT', srid=4326))

class Loops(Base, BaseFeaturesTable):
    __tablename__ = 'loops'
    geom = Column(Geometry('POINT', srid=4326))
