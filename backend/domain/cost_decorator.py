from abc import ABC, abstractmethod
from decimal import Decimal
from domain.money import money
from domain.enums import PricingRules

class IRentalCostComponent(ABC):
    @abstractmethod
    def get_cost(self) -> Decimal:
        pass

    @abstractmethod
    def get_description(self) -> str:
        pass

class BaseRentalCost(IRentalCostComponent):
    def __init__(self, amount):
        self._amount = money(amount)

    def get_cost(self) -> Decimal:
        return self._amount

    def get_description(self) -> str:
        return f"Базова оренда: {self._amount} грн"

class CostDecorator(IRentalCostComponent):
    def __init__(self, wrapped: IRentalCostComponent):
        self._wrapped = wrapped

    def get_cost(self) -> float:
        return self._wrapped.get_cost()

    def get_description(self) -> str:
        return self._wrapped.get_description()

class DamagedReturnPenaltyDecorator(CostDecorator):
    def __init__(self, wrapped: IRentalCostComponent, damage_fee):
        super().__init__(wrapped)
        self._damage_fee = money(damage_fee)

    def get_cost(self) -> Decimal:
        return money(self._wrapped.get_cost() + self._damage_fee)

    def get_description(self) -> str:
        return f"{self._wrapped.get_description()} + Штраф за неналежний стан: {self._damage_fee} грн"

class LateReturnPenaltyDecorator(CostDecorator):
    def __init__(self, wrapped: IRentalCostComponent, overdue_days: int, daily_rate):
        super().__init__(wrapped)
        self._penalty = money(
            Decimal(overdue_days)
            * Decimal(str(daily_rate))
            * PricingRules.OVERDUE_MULTIPLIER
        )

    def get_cost(self) -> Decimal:
        return money(self._wrapped.get_cost() + self._penalty)

    def get_description(self) -> str:
        return f"{self._wrapped.get_description()} + Пеня за прострочення: {self._penalty} грн"