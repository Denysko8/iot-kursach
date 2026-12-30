from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from threading import Barrier
from types import SimpleNamespace

from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from application.exceptions import ConflictError
from application.rental_service import RentalService
from application.report_service import ReportService
from database import Base
from domain.enums import RentalStatus, TransactionType
from domain.factories import RentalFactory
from domain.pricing_strategy import VehicleAgeAndTermPricingStrategy
from infrastructure.repositories import Repositories, RentalRepository
from models import Car, Client, FinancialTransaction, Rental
from schemas import RentalCreate, RentalReturn


def test_rental_service_creates_booking_and_rejects_overlapping_request(
    test_database,
):
    ids = test_database["ids"]
    with test_database["session_factory"]() as db:
        customer = db.get(Client, ids["customer_id"])
        service = RentalService(
            db,
            Repositories(db),
            VehicleAgeAndTermPricingStrategy(),
        )
        payload = RentalCreate(
            car_id=ids["new_car_id"],
            issue_date=date.today() + timedelta(days=2),
            expected_return_date=date.today() + timedelta(days=5),
        )

        rental = service.create_rental(payload, customer)
        assert rental.status == RentalStatus.PENDING.value
        assert rental.client_id == customer.id

        try:
            service.create_rental(payload, customer)
        except ConflictError:
            pass
        else:
            raise AssertionError("Overlapping rental request should be rejected")

        assert db.query(Rental).filter(
            Rental.car_id == ids["new_car_id"]
        ).count() == 1


def test_rental_service_uses_injected_pricing_strategy(test_database):
    ids = test_database["ids"]

    class FixedPricingStrategy:
        def __init__(self):
            self.calls = []

        def calculate_base_cost(self, car, days):
            self.calls.append((car.id, days))
            return Decimal("123.45")

    with test_database["session_factory"]() as db:
        customer = db.get(Client, ids["customer_id"])
        strategy = FixedPricingStrategy()
        service = RentalService(
            db,
            Repositories(db),
            strategy,
        )
        payload = RentalCreate(
            car_id=ids["new_car_id"],
            issue_date=date.today() + timedelta(days=2),
            expected_return_date=date.today() + timedelta(days=5),
        )

        rental = service.create_rental(payload, customer)
        cost = service.calculate_cost(ids["new_car_id"], 3)

        assert rental.base_cost == Decimal("123.45")
        assert cost["base_cost"] == Decimal("123.45")
        assert strategy.calls == [
            (ids["new_car_id"], 3),
            (ids["new_car_id"], 3),
        ]


def test_rental_service_issue_return_and_rejects_repeated_operations(
    test_database,
):
    ids = test_database["ids"]
    with test_database["session_factory"]() as db:
        customer = db.get(Client, ids["customer_id"])
        admin = db.get(Client, ids["admin_id"])
        car = db.get(Car, ids["new_car_id"])
        rental = RentalFactory.create(
            client_id=customer.id,
            car_id=car.id,
            issue_date=date.today(),
            expected_return_date=date.today() + timedelta(days=2),
            base_cost=Decimal("2000.00"),
        )
        db.add(rental)
        db.commit()
        service = RentalService(
            db,
            Repositories(db),
            VehicleAgeAndTermPricingStrategy(),
        )

        issued = service.issue_rental(rental.id, admin)
        assert issued.status == RentalStatus.ACTIVE.value
        assert issued.deposit_paid == Decimal("3000.00")

        try:
            service.issue_rental(rental.id, admin)
        except ConflictError:
            pass
        else:
            raise AssertionError("Repeated issue should be rejected")

        returned = service.return_rental(
            rental.id,
            RentalReturn(
                actual_return_date=date.today() + timedelta(days=2),
            ),
            admin,
        )
        assert returned.status == RentalStatus.COMPLETED.value
        transaction_types = {
            transaction.type
            for transaction in db.query(FinancialTransaction)
            .filter(FinancialTransaction.rental_id == rental.id)
            .all()
        }
        assert transaction_types == {
            TransactionType.DEPOSIT_IN.value,
            TransactionType.RENTAL_PAYMENT.value,
            TransactionType.DEPOSIT_OUT.value,
        }

        try:
            service.return_rental(
                rental.id,
                RentalReturn(actual_return_date=date.today() + timedelta(days=2)),
                admin,
            )
        except ConflictError:
            pass
        else:
            raise AssertionError("Repeated return should be rejected")


def test_report_service_builds_occupancy_and_financial_reports(test_database):
    ids = test_database["ids"]
    today = date.today()
    with test_database["session_factory"]() as db:
        completed = Rental(
            client_id=ids["customer_id"],
            car_id=ids["new_car_id"],
            issue_date=today - timedelta(days=1),
            expected_return_date=today,
            actual_return_date=today,
            deposit_paid=3000,
            deposit_returned=True,
            base_cost=2500,
            fine_amount=250,
            total_cost=2750,
            status=RentalStatus.FINED.value,
        )
        active = Rental(
            client_id=ids["customer_id"],
            car_id=ids["old_car_id"],
            issue_date=today - timedelta(days=1),
            expected_return_date=today + timedelta(days=1),
            deposit_paid=1500,
            deposit_returned=False,
            base_cost=3000,
            fine_amount=0,
            total_cost=3000,
            status=RentalStatus.ACTIVE.value,
        )
        db.add_all([completed, active])
        db.commit()
        service = ReportService(Repositories(db))

        occupancy = service.occupancy_report(
            today - timedelta(days=1),
            today,
        )
        financial = service.financial_report()

        assert occupancy["summary"].occupied_car_days == 3
        assert occupancy["summary"].fleet_capacity_car_days == 4
        assert financial["rental_revenue_total"] == Decimal("2500.00")
        assert financial["fine_revenue_total"] == Decimal("250.00")
        assert financial["active_deposits_total"] == Decimal("1500.00")


def test_concurrent_overlapping_bookings_create_only_one_rental(
    tmp_path,
    monkeypatch,
):
    engine = create_engine(
        URL.create("sqlite", database=str(tmp_path / "concurrent-bookings.db")),
        connect_args={"check_same_thread": False, "timeout": 10},
    )
    session_factory = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)
    with session_factory() as db:
        customer = Client(
            full_name="Concurrent Customer",
            address="Test Address",
            phone="+380000000101",
            email="concurrent@test.local",
            password="not-used-in-this-test",
            is_admin=False,
        )
        car = Car(
            brand="Test",
            model="Concurrent",
            car_type="Sedan",
            release_year=date.today().year,
            market_value=10000,
            daily_rate=1000,
            deposit_amount=3000,
            status="available",
        )
        db.add_all([customer, car])
        db.commit()
        customer_id = customer.id
        car_id = car.id

    barrier = Barrier(2)
    original_create = RentalRepository.create_if_available

    def synchronized_create(repository, rental):
        barrier.wait(timeout=5)
        return original_create(repository, rental)

    monkeypatch.setattr(
        RentalRepository,
        "create_if_available",
        synchronized_create,
    )

    def request_booking():
        with session_factory() as db:
            service = RentalService(
                db,
                Repositories(db),
                VehicleAgeAndTermPricingStrategy(),
            )
            customer = SimpleNamespace(id=customer_id, is_admin=False)
            payload = RentalCreate(
                car_id=car_id,
                issue_date=date.today() + timedelta(days=2),
                expected_return_date=date.today() + timedelta(days=5),
            )
            try:
                service.create_rental(payload, customer)
                return "created"
            except ConflictError:
                return "conflict"

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(lambda _: request_booking(), range(2)))

        assert sorted(outcomes) == ["conflict", "created"]
        with session_factory() as db:
            assert db.query(Rental).filter(Rental.car_id == car_id).count() == 1
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
