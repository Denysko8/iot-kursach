from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Float, Boolean, Date, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    address = Column(String, nullable=False)
    phone = Column(String, nullable=False, unique=True)
    email = Column(String, nullable=False, unique=True)
    password = Column(String, nullable=False)
    is_admin = Column(Boolean, default=False)

    rentals = relationship("Rental", back_populates="client")

class Car(Base):
    __tablename__ = "cars"

    id = Column(Integer, primary_key=True, index=True)
    brand = Column(String, nullable=False)
    model = Column(String, nullable=False)
    car_type = Column(String, nullable=False)       # Sedan, SUV, Hatchback
    release_year = Column(Integer, nullable=False)
    market_value = Column(Float, nullable=False)    # Вартість самого авто
    daily_rate = Column(Float, nullable=False)      # Ціна прокату за добу
    deposit_amount = Column(Float, nullable=False)  # Обов'язкова застава
    status = Column(String, default="available")    # available, rented, maintenance

    rentals = relationship("Rental", back_populates="car")

class Rental(Base):
    __tablename__ = "rentals"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    car_id = Column(Integer, ForeignKey("cars.id"), nullable=False)

    issue_date = Column(Date, nullable=False)
    expected_return_date = Column(Date, nullable=False)
    actual_return_date = Column(Date, nullable=True)

    deposit_paid = Column(Float, default=0.0)
    deposit_returned = Column(Boolean, default=False)

    base_cost = Column(Float, default=0.0)
    fine_amount = Column(Float, default=0.0)
    total_cost = Column(Float, default=0.0)
    status = Column(String, default="pending")      # pending, active, completed, fined

    client = relationship("Client", back_populates="rentals")
    car = relationship("Car", back_populates="rentals")
    transactions = relationship("FinancialTransaction", back_populates="rental")

class FinancialTransaction(Base):
    __tablename__ = "financial_transactions"

    id = Column(Integer, primary_key=True, index=True)
    rental_id = Column(Integer, ForeignKey("rentals.id"), nullable=False)
    type = Column(String, nullable=False)           # deposit_in, deposit_out, rental_payment, fine_payment
    amount = Column(Float, nullable=False)
    description = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    rental = relationship("Rental", back_populates="transactions")