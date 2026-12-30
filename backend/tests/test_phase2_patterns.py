from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from domain.factories import FinancialTransactionFactory, RentalFactory
from domain.money import money
from domain.specifications import (
    CarAvailableSpecification,
    RentalDatesOverlapSpecification,
    RentalDatesSpecification,
)
from application.unit_of_work import RentalUnitOfWork


class MockSession:
    def __init__(self):
        self.commits = 0
        self.rollbacks = 0
        self.refreshed = []

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def refresh(self, entity):
        self.refreshed.append(entity)


class MockRepositories:
    pass


def test_money_rounding_uses_cent_and_half_up():
    assert money("12.345") == Decimal("12.35")
    assert money(Decimal("0.1") + Decimal("0.2")) == Decimal("0.30")


def test_rental_factory_creates_pending_rental_with_decimal_money():
    start = date.today()
    rental = RentalFactory.create(
        client_id=1,
        car_id=2,
        issue_date=start,
        expected_return_date=start,
        base_cost="1250.50",
    )

    assert rental.status == "pending"
    assert rental.deposit_paid == Decimal("0.00")
    assert rental.base_cost == Decimal("1250.50")
    assert rental.total_cost == Decimal("1250.50")


def test_transaction_factory_creates_centralized_transaction():
    rental = SimpleNamespace(id=7)
    transaction = FinancialTransactionFactory.create(
        rental,
        "fine_payment",
        "500.125",
        "Штраф",
    )

    assert transaction.rental_id == 7
    assert transaction.type == "fine_payment"
    assert transaction.amount == Decimal("500.13")
    assert transaction.description == "Штраф"


def test_availability_dates_and_overlap_specifications():
    available = SimpleNamespace(status="available")
    unavailable = SimpleNamespace(status="rented")
    assert CarAvailableSpecification().is_satisfied_by(available)
    assert not CarAvailableSpecification().is_satisfied_by(unavailable)

    today = date.today()
    valid_payload = SimpleNamespace(
        issue_date=today,
        expected_return_date=today,
    )
    invalid_payload = SimpleNamespace(
        issue_date=today,
        expected_return_date=today,
    )
    assert RentalDatesSpecification(today=today).is_satisfied_by(valid_payload) is False
    assert RentalDatesSpecification(today=today).is_satisfied_by(invalid_payload) is False

    class NoOverlapRepository:
        def find_overlap(self, **kwargs):
            return None

    payload = SimpleNamespace(
        car_id=3,
        issue_date=today,
        expected_return_date=today,
    )
    assert RentalDatesOverlapSpecification(
        NoOverlapRepository()
    ).is_satisfied_by(payload)


def test_unit_of_work_commits_or_rolls_back_once():
    session = MockSession()
    unit = RentalUnitOfWork(session, MockRepositories())
    entity = object()

    unit.commit()
    unit.refresh(entity)
    assert session.commits == 1
    assert session.refreshed == [entity]

    unit.rollback()
    assert session.rollbacks == 1
