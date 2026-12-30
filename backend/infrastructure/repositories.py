from datetime import date
from typing import Optional, Protocol

from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import update

from models import Car, Client, FinancialTransaction, Rental
from domain.enums import CarStatus, RentalStatus
from domain.ports import IFinancialTransactionRepository


class IClientRepository(Protocol):
    def get_by_id(self, client_id: int) -> Optional[Client]: ...

    def get_by_email(self, email: str) -> Optional[Client]: ...

    def email_or_phone_exists(self, email: str, phone: str) -> bool: ...

    def list_all(self) -> list[Client]: ...

    def list_customers(self) -> list[Client]: ...

    def add(self, client: Client) -> None: ...

    def add_many(self, clients: list[Client]) -> None: ...


class ICarRepository(Protocol):
    def get_by_id(self, car_id: int) -> Optional[Car]: ...

    def list_all(
        self,
        status: Optional[str] = None,
        brand: Optional[str] = None,
        include_rentals: bool = False,
    ) -> list[Car]: ...

    def has_rentals(self, car_id: int) -> bool: ...

    def add(self, car: Car) -> None: ...

    def add_many(self, cars: list[Car]) -> None: ...

    def delete(self, car: Car) -> None: ...


class IRentalRepository(Protocol):
    def get_by_id(self, rental_id: int) -> Optional[Rental]: ...
    def get_by_id_for_update(self, rental_id: int) -> Optional[Rental]: ...

    def list_all(
        self,
        client_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> list[Rental]: ...

    def find_overlap(
        self,
        car_id: int,
        issue_date: date,
        expected_return_date: date,
    ) -> Optional[Rental]: ...

    def add(self, rental: Rental) -> None: ...
    def create_if_available(self, rental: Rental) -> bool: ...

    def add_many(self, rentals: list[Rental]) -> None: ...


class ClientRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, client_id: int) -> Optional[Client]:
        return self.db.query(Client).filter(Client.id == client_id).first()

    def get_by_email(self, email: str) -> Optional[Client]:
        return self.db.query(Client).filter(Client.email == email).first()

    def email_or_phone_exists(self, email: str, phone: str) -> bool:
        return self.db.query(Client.id).filter(
            (Client.email == email) | (Client.phone == phone)
        ).first() is not None

    def list_all(self) -> list[Client]:
        return self.db.query(Client).order_by(Client.id).all()

    def list_customers(self) -> list[Client]:
        return (
            self.db.query(Client)
            .filter(Client.is_admin.is_(False))
            .order_by(Client.full_name, Client.id)
            .all()
        )

    def add(self, client: Client) -> None:
        self.db.add(client)

    def add_many(self, clients: list[Client]) -> None:
        self.db.add_all(clients)


class CarRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, car_id: int) -> Optional[Car]:
        return self.db.query(Car).filter(Car.id == car_id).first()

    def list_all(
        self,
        status: Optional[str] = None,
        brand: Optional[str] = None,
        include_rentals: bool = False,
    ) -> list[Car]:
        query = self.db.query(Car)
        if status:
            query = query.filter(Car.status == status)
        if brand:
            query = query.filter(Car.brand.ilike(f"%{brand}%"))
        if include_rentals:
            query = query.options(selectinload(Car.rentals))
        return query.order_by(Car.brand, Car.model).all()

    def has_rentals(self, car_id: int) -> bool:
        return self.db.query(Rental.id).filter(Rental.car_id == car_id).first() is not None

    def add(self, car: Car) -> None:
        self.db.add(car)

    def add_many(self, cars: list[Car]) -> None:
        self.db.add_all(cars)

    def delete(self, car: Car) -> None:
        self.db.delete(car)


class RentalRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, rental_id: int) -> Optional[Rental]:
        return (
            self.db.query(Rental)
            .options(joinedload(Rental.client), joinedload(Rental.car))
            .filter(Rental.id == rental_id)
            .first()
        )

    def get_by_id_for_update(self, rental_id: int) -> Optional[Rental]:
        return (
            self.db.query(Rental)
            .options(joinedload(Rental.client), joinedload(Rental.car))
            .filter(Rental.id == rental_id)
            .with_for_update()
            .first()
        )

    def list_all(
        self,
        client_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> list[Rental]:
        query = self.db.query(Rental).options(
            joinedload(Rental.client),
            joinedload(Rental.car),
        )
        if client_id is not None:
            query = query.filter(Rental.client_id == client_id)
        if status:
            query = query.filter(Rental.status == status)
        return query.order_by(Rental.id.desc()).all()

    def find_overlap(
        self,
        car_id: int,
        issue_date: date,
        expected_return_date: date,
    ) -> Optional[Rental]:
        return self.db.query(Rental).filter(
            Rental.car_id == car_id,
            Rental.status.in_((
                RentalStatus.PENDING.value,
                RentalStatus.ACTIVE.value,
            )),
            Rental.issue_date < expected_return_date,
            Rental.expected_return_date > issue_date,
        ).first()

    def add(self, rental: Rental) -> None:
        self.db.add(rental)

    def create_if_available(self, rental: Rental) -> bool:
        if self.db.get_bind().dialect.name == "sqlite":
            lock_result = self.db.execute(
                update(Car)
                .where(Car.id == rental.car_id)
                .values(status=Car.status)
            )
            if lock_result.rowcount == 0:
                return False

        car = (
            self.db.query(Car)
            .filter(Car.id == rental.car_id)
            .with_for_update()
            .populate_existing()
            .first()
        )
        if car is None or car.status != CarStatus.AVAILABLE.value:
            return False

        overlap = self.find_overlap(
            car_id=rental.car_id,
            issue_date=rental.issue_date,
            expected_return_date=rental.expected_return_date,
        )
        if overlap is not None:
            return False

        rental.car = car
        self.db.add(rental)
        return True

    def add_many(self, rentals: list[Rental]) -> None:
        self.db.add_all(rentals)


class FinancialTransactionRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, transaction: FinancialTransaction) -> None:
        self.db.add(transaction)

    def add_many(self, transactions: list[FinancialTransaction]) -> None:
        self.db.add_all(transactions)


class Repositories:
    def __init__(self, db: Session):
        self.clients: IClientRepository = ClientRepository(db)
        self.cars: ICarRepository = CarRepository(db)
        self.rentals: IRentalRepository = RentalRepository(db)
        self.transactions: IFinancialTransactionRepository = (
            FinancialTransactionRepository(db)
        )
