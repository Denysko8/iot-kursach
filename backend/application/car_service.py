from infrastructure.repositories import Repositories

from application.exceptions import ConflictError, NotFoundError, ValidationError
from models import Car


class CarService:
    def __init__(self, db, repositories: Repositories):
        self.db = db
        self.repositories = repositories

    def list_cars(self, status=None, brand=None):
        return self.repositories.cars.list_all(status=status, brand=brand)

    def get_car(self, car_id: int) -> Car:
        car = self.repositories.cars.get_by_id(car_id)
        if not car:
            raise NotFoundError("Автомобіль не знайдено")
        return car

    def create_car(self, payload) -> Car:
        car = Car(**payload.model_dump())
        self.repositories.cars.add(car)
        self.db.commit()
        self.db.refresh(car)
        return car

    def update_car(self, car_id: int, payload) -> Car:
        car = self.get_car(car_id)
        changes = payload.model_dump(exclude_unset=True)
        if "status" in changes and changes["status"] not in {
            "available",
            "rented",
            "maintenance",
        }:
            raise ValidationError("Неприпустимий статус автомобіля")

        for field, value in changes.items():
            setattr(car, field, value)
        self.db.commit()
        self.db.refresh(car)
        return car

    def delete_car(self, car_id: int) -> None:
        car = self.get_car(car_id)
        if self.repositories.cars.has_rentals(car_id):
            raise ConflictError(
                "Автомобіль має угоди і не може бути видалений"
            )
        self.repositories.cars.delete(car)
        self.db.commit()
