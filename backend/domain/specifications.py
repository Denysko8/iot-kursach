from abc import ABC, abstractmethod
from datetime import date
from domain.enums import CarStatus, RentalStatus


class ISpecification(ABC):
    @abstractmethod
    def is_satisfied_by(self, candidate) -> bool:
        pass

    def and_(self, other):
        return AndSpecification(self, other)


class AndSpecification(ISpecification):
    def __init__(self, left, right):
        self.left = left
        self.right = right

    def is_satisfied_by(self, candidate) -> bool:
        return (
            self.left.is_satisfied_by(candidate)
            and self.right.is_satisfied_by(candidate)
        )


class CarAvailableSpecification(ISpecification):
    def is_satisfied_by(self, car) -> bool:
        return car is not None and car.status == CarStatus.AVAILABLE.value


class RentalDatesSpecification(ISpecification):
    def __init__(self, today=None):
        self.today = today or date.today()

    def is_satisfied_by(self, payload) -> bool:
        if payload.issue_date < self.today:
            return False
        if payload.expected_return_date < payload.issue_date:
            return False
        return (
            payload.expected_return_date - payload.issue_date
        ).days >= 1


class RentalDatesOverlapSpecification(ISpecification):
    def __init__(self, rentals_repository):
        self.rentals_repository = rentals_repository

    def is_satisfied_by(self, candidate) -> bool:
        if hasattr(candidate, "car_id"):
            car_id = candidate.car_id
            issue_date = candidate.issue_date
            expected_return_date = candidate.expected_return_date
        else:
            car_id = candidate["car_id"]
            issue_date = candidate["issue_date"]
            expected_return_date = candidate["expected_return_date"]

        return self.rentals_repository.find_overlap(
            car_id=car_id,
            issue_date=issue_date,
            expected_return_date=expected_return_date,
        ) is None


class RentalCanBeIssuedSpecification(ISpecification):
    def is_satisfied_by(self, rental) -> bool:
        return (
            rental is not None
            and rental.status == RentalStatus.PENDING.value
            and rental.car.status == CarStatus.AVAILABLE.value
        )


class RentalCanBeReturnedSpecification(ISpecification):
    def is_satisfied_by(self, candidate) -> bool:
        rental, actual_return_date = candidate
        return (
            rental is not None
            and rental.status == RentalStatus.ACTIVE.value
            and actual_return_date >= rental.issue_date
        )


class UserCanManageRentalSpecification(ISpecification):
    def __init__(self, user):
        self.user = user

    def is_satisfied_by(self, rental) -> bool:
        if rental is None:
            return False
        return self.user.is_admin or rental.client_id == self.user.id
