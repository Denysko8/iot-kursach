from datetime import datetime

from domain.money import money
from domain.enums import RentalStatus, TransactionType
from models import FinancialTransaction, Rental


class RentalFactory:
    @staticmethod
    def create(
        *,
        client_id,
        car_id,
        issue_date,
        expected_return_date,
        base_cost,
    ) -> Rental:
        base_cost = money(base_cost)
        return Rental(
            client_id=client_id,
            car_id=car_id,
            issue_date=issue_date,
            expected_return_date=expected_return_date,
            deposit_paid=money(0),
            deposit_returned=False,
            base_cost=base_cost,
            total_cost=base_cost,
            fine_amount=money(0),
            status=RentalStatus.PENDING.value,
        )


class FinancialTransactionFactory:
    @staticmethod
    def create(
        rental,
        transaction_type,
        amount,
        description="",
    ) -> FinancialTransaction:
        return FinancialTransaction(
            rental_id=rental.id,
            type=transaction_type,
            amount=money(amount),
            description=description,
            timestamp=datetime.utcnow(),
        )
