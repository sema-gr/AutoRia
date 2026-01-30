from sqlalchemy import Column, String, BigInteger, Integer, DateTime, Float
from sqlalchemy.orm import DeclarativeBase
from datetime import datetime

class Base(DeclarativeBase):
    pass

class AutoRiaCar(Base):
    __tablename__ = "cars"

    url = Column(String, primary_key=True, unique=True)
    title = Column(String, nullable=False)
    price_usd = Column(Float)
    odometer = Column(Integer)
    username = Column(String)
    phone_number = Column(BigInteger)
    image_url = Column(String)
    images_count = Column(Integer)
    car_number = Column(String, nullable=True)
    car_vin = Column(String, nullable=True)
    datetime_found = Column(DateTime, default=datetime.utcnow)