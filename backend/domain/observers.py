from abc import ABC, abstractmethod
from models import Rental, FinancialTransaction
from infrastructure.repositories import IFinancialTransactionRepository
from domain.factories import FinancialTransactionFactory
from domain.enums import CarStatus, TransactionType

class IRentalObserver(ABC):
    @abstractmethod
    def update(self, rental: Rental, event_type: str, amount: float = 0.0, note: str = ""):
        pass

class FinancialAuditObserver(IRentalObserver):
    def __init__(self, transactions: IFinancialTransactionRepository):
        self.transactions = transactions

    def update(self, rental: Rental, event_type: str, amount=0, note: str = ""):
        if amount > 0:
            tx = FinancialTransactionFactory.create(
                rental=rental,
                transaction_type=event_type,
                amount=amount,
                description=note,
            )
            self.transactions.add(tx)

class CarStatusObserver(IRentalObserver):
    def update(self, rental: Rental, event_type: str, amount: float = 0.0, note: str = ""):
        if event_type == TransactionType.DEPOSIT_IN.value:
            rental.car.status = CarStatus.RENTED.value
        elif event_type in (
            TransactionType.DEPOSIT_OUT.value,
            TransactionType.FINE_PAYMENT.value,
        ):
            rental.car.status = CarStatus.AVAILABLE.value