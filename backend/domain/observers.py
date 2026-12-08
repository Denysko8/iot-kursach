from abc import ABC, abstractmethod
from sqlalchemy.orm import Session
from models import Rental, FinancialTransaction

class IRentalObserver(ABC):
    @abstractmethod
    def update(self, rental: Rental, event_type: str, amount: float = 0.0, note: str = ""):
        pass

class FinancialAuditObserver(IRentalObserver):
    def __init__(self, db: Session):
        self.db = db

    def update(self, rental: Rental, event_type: str, amount: float = 0.0, note: str = ""):
        if amount > 0:
            tx = FinancialTransaction(
                rental_id=rental.id,
                type=event_type,
                amount=amount,
                description=note
            )
            self.db.add(tx)

class CarStatusObserver(IRentalObserver):
    def update(self, rental: Rental, event_type: str, amount: float = 0.0, note: str = ""):
        if event_type == "deposit_in":
            rental.car.status = "rented"
        elif event_type in ("deposit_out", "fine_payment"):
            rental.car.status = "available"