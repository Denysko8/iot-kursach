from datetime import date

from application.exceptions import ConflictError, NotFoundError, ValidationError
from domain.observers import CarStatusObserver, FinancialAuditObserver
from domain.pricing_strategy import VehicleAgeAndTermPricingStrategy
from domain.rental_state import RentalContext
from models import Rental
from infrastructure.repositories import Repositories


class RentalService:
    def __init__(self, db, repositories: Repositories):
        self.db = db
        self.repositories = repositories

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
        if payload.issue_date < date.today():
            raise ValidationError("Дата видачі не може бути в минулому")
        if payload.expected_return_date < payload.issue_date:
            raise ValidationError("Дата повернення раніше дати видачі")

        days = (payload.expected_return_date - payload.issue_date).days
        if days < 1:
            raise ValidationError("Термін прокату має бути хоча б одна доба")

        overlapping = self.repositories.rentals.find_overlap(
            car_id=car.id,
            issue_date=payload.issue_date,
            expected_return_date=payload.expected_return_date,
        )
        if overlapping:
            raise ConflictError(
                "На цей автомобіль уже є заявка або угода на обрані дати"
            )
        if car.status != "available":
            raise ConflictError("Автомобіль зараз недоступний")

        base_cost = VehicleAgeAndTermPricingStrategy().calculate_base_cost(
            car,
            days,
        )
        rental = Rental(
            client_id=current_user.id,
            car_id=payload.car_id,
            issue_date=payload.issue_date,
            expected_return_date=payload.expected_return_date,
            deposit_paid=0,
            deposit_returned=False,
            base_cost=base_cost,
            total_cost=base_cost,
            fine_amount=0,
            status="pending",
        )
        self.repositories.rentals.add(rental)
        self.db.commit()
        self.db.refresh(rental)
        return rental

    def issue_rental(self, rental_id: int) -> Rental:
        rental = self.repositories.rentals.get_by_id(rental_id)
        if not rental:
            raise NotFoundError("Угоду не знайдено")

        context = RentalContext(rental)
        context.attach(
            FinancialAuditObserver(self.repositories.transactions)
        )
        context.attach(CarStatusObserver())
        try:
            context.issue_car()
            self.db.commit()
            self.db.refresh(rental)
            return rental
        except ValueError as exc:
            self.db.rollback()
            raise ConflictError(str(exc)) from exc

    def return_rental(self, rental_id: int, payload) -> Rental:
        rental = self.repositories.rentals.get_by_id(rental_id)
        if not rental:
            raise NotFoundError("Угоду не знайдено")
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
            context.return_car(
                payload.actual_return_date,
                payload.is_damaged,
                payload.damage_fee,
            )
            self.db.commit()
            self.db.refresh(rental)
            return rental
        except ValueError as exc:
            self.db.rollback()
            raise ConflictError(str(exc)) from exc

    def calculate_cost(self, car_id: int, days: int):
        car = self.repositories.cars.get_by_id(car_id)
        if not car:
            raise NotFoundError("Автомобіль не знайдено")
        base_cost = VehicleAgeAndTermPricingStrategy().calculate_base_cost(
            car,
            days,
        )
        return {
            "car_id": car.id,
            "days": days,
            "base_cost": base_cost,
            "deposit_amount": car.deposit_amount,
            "daily_rate": car.daily_rate,
        }
