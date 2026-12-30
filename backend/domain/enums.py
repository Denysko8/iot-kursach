from enum import Enum
from decimal import Decimal


class CarStatus(str, Enum):
    AVAILABLE = "available"
    RENTED = "rented"
    MAINTENANCE = "maintenance"

    @classmethod
    def values(cls) -> set[str]:
        return {item.value for item in cls}


class RentalStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    FINED = "fined"

    @classmethod
    def values(cls) -> set[str]:
        return {item.value for item in cls}


class TransactionType(str, Enum):
    DEPOSIT_IN = "deposit_in"
    DEPOSIT_OUT = "deposit_out"
    RENTAL_PAYMENT = "rental_payment"
    FINE_PAYMENT = "fine_payment"


class PricingRules:
    NEW_CAR_AGE_YEARS = 2
    OLD_CAR_AGE_YEARS = 7
    NEW_CAR_MULTIPLIER = Decimal("1.15")
    OLD_CAR_MULTIPLIER = Decimal("0.85")
    WEEK_DISCOUNT = Decimal("0.90")
    TWO_WEEK_DISCOUNT = Decimal("0.80")
    OVERDUE_MULTIPLIER = Decimal("1.50")
