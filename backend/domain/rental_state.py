from abc import ABC, abstractmethod
from datetime import date
from models import Rental
from domain.cost_decorator import BaseRentalCost, DamagedReturnPenaltyDecorator, LateReturnPenaltyDecorator
from domain.money import money
from domain.enums import CarStatus, RentalStatus, TransactionType

class RentalContext:
    def __init__(self, rental: Rental):
        self.rental = rental
        self._observers = []
        self._state = self._resolve_state(rental.status)

    def _resolve_state(self, status: str) -> "IRentalState":
        mapping = {
            RentalStatus.PENDING.value: PendingDepositState(),
            RentalStatus.ACTIVE.value: ActiveRentalState(),
            RentalStatus.COMPLETED.value: CompletedState(),
            RentalStatus.FINED.value: FinedState(),
        }
        return mapping.get(status, PendingDepositState())

    def attach(self, observer):
        self._observers.append(observer)

    def notify(self, event_type: str, amount: float = 0.0, note: str = ""):
        for obs in self._observers:
            obs.update(self.rental, event_type, amount, note)

    def set_state(self, state: "IRentalState"):
        self._state = state

    def issue_car(self):
        self._state.issue_car(self)

    def return_car(self, actual_return: date, is_damaged: bool, damage_fee: float = 0.0):
        self._state.return_car(self, actual_return, is_damaged, damage_fee)

class IRentalState(ABC):
    @abstractmethod
    def issue_car(self, ctx: RentalContext):
        pass

    @abstractmethod
    def return_car(self, ctx: RentalContext, actual_return: date, is_damaged: bool, damage_fee: float):
        pass

class PendingDepositState(IRentalState):
    def issue_car(self, ctx: RentalContext):
        rental = ctx.rental
        if rental.car.status != CarStatus.AVAILABLE.value:
            raise ValueError("Автомобіль зараз недоступний для видачі")

        deposit = rental.car.deposit_amount
        rental.deposit_paid = deposit
        rental.status = RentalStatus.ACTIVE.value
        ctx.set_state(ActiveRentalState())

        ctx.notify(TransactionType.DEPOSIT_IN.value, deposit, f"Прийнято заставу за авто {rental.car.brand} {rental.car.model}")

    def return_car(self, ctx: RentalContext, actual_return: date, is_damaged: bool, damage_fee: float):
        raise ValueError("Неможливо повернути авто, яке ще не було видане")

class ActiveRentalState(IRentalState):
    def issue_car(self, ctx: RentalContext):
        raise ValueError("Автомобіль уже виданий клієнту")

    def return_car(self, ctx: RentalContext, actual_return: date, is_damaged: bool, damage_fee: float):
        rental = ctx.rental
        rental.actual_return_date = actual_return

        # Застосування Decorator для розрахунку фінальної вартості зі штрафами
        cost_component = BaseRentalCost(rental.base_cost)

        overdue_days = (actual_return - rental.expected_return_date).days
        if overdue_days > 0:
            cost_component = LateReturnPenaltyDecorator(cost_component, overdue_days, rental.car.daily_rate)

        if is_damaged and damage_fee > 0:
            cost_component = DamagedReturnPenaltyDecorator(cost_component, damage_fee)

        final_total = cost_component.get_cost()
        fines = money(final_total - rental.base_cost)

        rental.fine_amount = fines
        rental.total_cost = final_total

        # Оплата базової оренди
        ctx.notify(TransactionType.RENTAL_PAYMENT.value, rental.base_cost, cost_component.get_description())

        # Успішне повернення застави після перевірки авто
        rental.deposit_returned = True
        ctx.notify(TransactionType.DEPOSIT_OUT.value, rental.deposit_paid, "Повернення повної застави клієнту")

        if fines > 0:
            rental.status = RentalStatus.FINED.value
            ctx.set_state(FinedState())
            ctx.notify(TransactionType.FINE_PAYMENT.value, fines, "Сплата штрафу при поверненні")
        else:
            rental.status = RentalStatus.COMPLETED.value
            ctx.set_state(CompletedState())

class CompletedState(IRentalState):
    def issue_car(self, ctx: RentalContext):
        raise ValueError("Угода вже завершена")

    def return_car(self, ctx: RentalContext, actual_return: date, is_damaged: bool, damage_fee: float):
        raise ValueError("Автомобіль уже повернуто")

class FinedState(IRentalState):
    def issue_car(self, ctx: RentalContext):
        raise ValueError("Угода закрита зі штрафом")

    def return_car(self, ctx: RentalContext, actual_return: date, is_damaged: bool, damage_fee: float):
        raise ValueError("Автомобіль уже повернуто")