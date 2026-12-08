from abc import ABC, abstractmethod

class IRentalCostComponent(ABC):
    @abstractmethod
    def get_cost(self) -> float:
        pass

    @abstractmethod
    def get_description(self) -> str:
        pass

class BaseRentalCost(IRentalCostComponent):
    def __init__(self, amount: float):
        self._amount = amount

    def get_cost(self) -> float:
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
    def __init__(self, wrapped: IRentalCostComponent, damage_fee: float):
        super().__init__(wrapped)
        self._damage_fee = damage_fee

    def get_cost(self) -> float:
        return round(self._wrapped.get_cost() + self._damage_fee, 2)

    def get_description(self) -> str:
        return f"{self._wrapped.get_description()} + Штраф за неналежний стан: {self._damage_fee} грн"

class LateReturnPenaltyDecorator(CostDecorator):
    def __init__(self, wrapped: IRentalCostComponent, overdue_days: int, daily_rate: float):
        super().__init__(wrapped)
        self._penalty = round(overdue_days * daily_rate * 1.5, 2)

    def get_cost(self) -> float:
        return round(self._wrapped.get_cost() + self._penalty, 2)

    def get_description(self) -> str:
        return f"{self._wrapped.get_description()} + Пеня за прострочення: {self._penalty} грн"