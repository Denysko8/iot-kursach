from datetime import date, timedelta
from types import SimpleNamespace

from domain.enums import CarStatus, RentalStatus, TransactionType, PricingRules
from domain.specifications import (
    CarAvailableSpecification,
    RentalCanBeIssuedSpecification,
    RentalCanBeReturnedSpecification,
    UserCanManageRentalSpecification,
)


def test_domain_enums_unify_statuses_and_pricing_rules():
    assert CarStatus.values() == {
        "available",
        "rented",
        "maintenance",
    }
    assert RentalStatus.PENDING.value == "pending"
    assert TransactionType.FINE_PAYMENT.value == "fine_payment"
    assert str(PricingRules.NEW_CAR_MULTIPLIER) == "1.15"


def test_issue_and_return_specifications_reject_repeated_operations():
    car = SimpleNamespace(status=CarStatus.AVAILABLE.value)
    pending_rental = SimpleNamespace(
        status=RentalStatus.PENDING.value,
        car=car,
    )
    active_rental = SimpleNamespace(
        status=RentalStatus.ACTIVE.value,
        issue_date=date.today(),
    )
    completed_rental = SimpleNamespace(
        status=RentalStatus.COMPLETED.value,
        issue_date=date.today(),
    )

    assert RentalCanBeIssuedSpecification().is_satisfied_by(pending_rental)
    assert not RentalCanBeIssuedSpecification().is_satisfied_by(completed_rental)
    assert RentalCanBeReturnedSpecification().is_satisfied_by(
        (active_rental, date.today())
    )
    assert not RentalCanBeReturnedSpecification().is_satisfied_by(
        (completed_rental, date.today())
    )


def test_customer_cannot_manage_other_customer_rental():
    customer = SimpleNamespace(id=10, is_admin=False)
    own_rental = SimpleNamespace(client_id=10)
    foreign_rental = SimpleNamespace(client_id=11)

    specification = UserCanManageRentalSpecification(customer)
    assert specification.is_satisfied_by(own_rental)
    assert not specification.is_satisfied_by(foreign_rental)


def test_admin_can_manage_any_rental():
    admin = SimpleNamespace(id=1, is_admin=True)
    foreign_rental = SimpleNamespace(client_id=99)

    assert UserCanManageRentalSpecification(
        admin
    ).is_satisfied_by(foreign_rental)


def test_car_availability_specification():
    assert CarAvailableSpecification().is_satisfied_by(
        SimpleNamespace(status=CarStatus.AVAILABLE.value)
    )
    assert not CarAvailableSpecification().is_satisfied_by(
        SimpleNamespace(status=CarStatus.RENTED.value)
    )
