from datetime import date

from application.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from domain.observers import CarStatusObserver, FinancialAuditObserver
from domain.pricing_strategy import IPricingStrategy
from domain.rental_state import RentalContext
from domain.factories import RentalFactory
from application.unit_of_work import RentalUnitOfWork
from domain.specifications import (
    CarAvailableSpecification,
    RentalDatesSpecification,
    RentalCanBeIssuedSpecification,
    RentalCanBeReturnedSpecification,
    UserCanManageRentalSpecification,
)
from models import Rental
from infrastructure.repositories import Repositories


class RentalService:
    def __init__(
        self,
        db,
        repositories: Repositories,
        pricing_strategy: IPricingStrategy,
    ):
        self.db = db
        self.repositories = repositories
        self.pricing_strategy = pricing_strategy
        self.unit_of_work = RentalUnitOfWork(db, repositories)

    def list_rentals(self, current_user, client_id=None, status=None):
        if not current_user.is_admin:
            client_id = current_user.id
        return self.repositories.rentals.list_all(
            client_id=client_id,
            status=status,
        )

    def create_rental(self, payload, current_user) -> Rental:
        car = self.repositories.cars.get_by_id(payload.car_id)
        if not car:
            raise NotFoundError("Автомобіль не знайдено")
        if not RentalDatesSpecification().is_satisfied_by(payload):
            if payload.issue_date < date.today():
                raise ValidationError("Дата видачі не може бути в минулому")
            if payload.expected_return_date < payload.issue_date:
                raise ValidationError("Дата повернення раніше дати видачі")
            raise ValidationError("Термін прокату має бути хоча б одна доба")

        days = (payload.expected_return_date - payload.issue_date).days
        if days < 1:
            raise ValidationError("Термін прокату має бути хоча б одна доба")

        if not CarAvailableSpecification().is_satisfied_by(car):
            raise ConflictError("Автомобіль зараз недоступний")

        base_cost = self.pricing_strategy.calculate_base_cost(car, days)
        rental = RentalFactory.create(
            client_id=current_user.id,
            car_id=payload.car_id,
            issue_date=payload.issue_date,
            expected_return_date=payload.expected_return_date,
            base_cost=base_cost,
        )
        if not self.repositories.rentals.create_if_available(rental):
            raise ConflictError(
                "На цей автомобіль уже є заявка або угода на обрані дати"
            )
        self.unit_of_work.commit()
        self.unit_of_work.refresh(rental)
        return rental

    def issue_rental(self, rental_id: int, current_user) -> Rental:
        rental = self.repositories.rentals.get_by_id_for_update(rental_id)
        if not rental:
            raise NotFoundError("Угоду не знайдено")
        if not UserCanManageRentalSpecification(current_user).is_satisfied_by(rental):
            raise ForbiddenError("Користувач не може керувати цією угодою")

        context = RentalContext(rental)
        context.attach(
            FinancialAuditObserver(self.repositories.transactions)
        )
        context.attach(CarStatusObserver())
        try:
            if not RentalCanBeIssuedSpecification().is_satisfied_by(rental):
                raise ValueError(
                    "Автомобіль зараз недоступний для видачі"
                )
            context.issue_car()
            self.unit_of_work.commit()
            self.unit_of_work.refresh(rental)
            return rental
        except ValueError as exc:
            self.unit_of_work.rollback()
            raise ConflictError(str(exc)) from exc

    def return_rental(self, rental_id: int, payload, current_user) -> Rental:
        rental = self.repositories.rentals.get_by_id_for_update(rental_id)
        if not rental:
            raise NotFoundError("Угоду не знайдено")
        if not UserCanManageRentalSpecification(current_user).is_satisfied_by(rental):
            raise ForbiddenError("Користувач не може керувати цією угодою")
        if payload.actual_return_date < rental.issue_date:
            raise ValidationError(
                "Фактична дата повернення раніше дати видачі"
            )

        context = RentalContext(rental)
        context.attach(
            FinancialAuditObserver(self.repositories.transactions)
        )
        context.attach(CarStatusObserver())
        try:
            if not RentalCanBeReturnedSpecification().is_satisfied_by(
                (rental, payload.actual_return_date)
            ):
                raise ValueError("Автомобіль не можна повернути у поточному стані")
            context.return_car(
                payload.actual_return_date,
                payload.is_damaged,
                payload.damage_fee,
            )
            self.unit_of_work.commit()
            self.unit_of_work.refresh(rental)
            return rental
        except ValueError as exc:
            self.unit_of_work.rollback()
            raise ConflictError(str(exc)) from exc

    def calculate_cost(self, car_id: int, days: int):
        car = self.repositories.cars.get_by_id(car_id)
        if not car:
            raise NotFoundError("Автомобіль не знайдено")
        base_cost = self.pricing_strategy.calculate_base_cost(car, days)
        return {
            "car_id": car.id,
            "days": days,
            "base_cost": base_cost,
            "deposit_amount": car.deposit_amount,
            "daily_rate": car.daily_rate,
        }
