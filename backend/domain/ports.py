from typing import Protocol

from models import FinancialTransaction


class IFinancialTransactionRepository(Protocol):
    def add(self, transaction: FinancialTransaction) -> None: ...

    def add_many(self, transactions: list[FinancialTransaction]) -> None: ...
