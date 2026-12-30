from datetime import date, datetime
from typing import Optional
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={Decimal: float},
    )


class ClientRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    address: str = Field(min_length=3, max_length=300)
    phone: str = Field(min_length=7, max_length=30)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class ClientLogin(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str


class ClientOut(ORMModel):
    id: int
    full_name: str
    address: str
    phone: str
    email: str
    is_admin: bool


class ClientSummary(ORMModel):
    id: int
    full_name: str
    address: str
    phone: str
    email: str


class AuthResponse(BaseModel):
    message: str
    client: ClientOut
    access_token: str
    token_type: str = "bearer"


class CarBase(BaseModel):
    brand: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    car_type: str = Field(min_length=1, max_length=50)
    release_year: int = Field(ge=1900, le=2100)
    market_value: Decimal = Field(gt=0)
    daily_rate: Decimal = Field(gt=0)
    deposit_amount: Decimal = Field(gt=0)


class CarCreate(CarBase):
    pass


class CarUpdate(BaseModel):
    brand: Optional[str] = Field(default=None, min_length=1, max_length=100)
    model: Optional[str] = Field(default=None, min_length=1, max_length=100)
    car_type: Optional[str] = Field(default=None, min_length=1, max_length=50)
    release_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    market_value: Optional[Decimal] = Field(default=None, gt=0)
    daily_rate: Optional[Decimal] = Field(default=None, gt=0)
    deposit_amount: Optional[Decimal] = Field(default=None, gt=0)
    status: Optional[str] = None


class CarOut(ORMModel, CarBase):
    id: int
    status: str


class RentalCreate(BaseModel):
    car_id: int = Field(gt=0)
    issue_date: date
    expected_return_date: date


class RentalIssue(BaseModel):
    pass


class RentalReturn(BaseModel):
    actual_return_date: date
    is_damaged: bool = False
    damage_fee: Decimal = Field(default=0, ge=0)


class RentalOut(ORMModel):
    id: int
    client_id: int
    car_id: int
    issue_date: date
    expected_return_date: date
    actual_return_date: Optional[date] = None
    deposit_paid: Decimal
    deposit_returned: bool
    base_cost: Decimal
    fine_amount: Decimal
    total_cost: Decimal
    status: str
    client: Optional[ClientOut] = None
    car: Optional[CarOut] = None


class CostCalculation(BaseModel):
    model_config = ConfigDict(json_encoders={Decimal: float})
    car_id: int
    days: int = Field(gt=0)
    base_cost: Decimal
    deposit_amount: Decimal
    daily_rate: Decimal


class OccupancyItem(BaseModel):
    car_id: int
    brand: str
    model: str
    status: str
    rental_count: int
    active_rental_count: int
    period_rented_days: int
    expected_free_date: Optional[date] = None


class OccupancySummary(BaseModel):
    total_cars: int
    available: int
    rented: int
    maintenance: int
    period_start: date
    period_end: date
    period_days: int
    occupied_car_days: int
    fleet_capacity_car_days: int
    utilization_percent: float


class OccupancyReport(BaseModel):
    summary: OccupancySummary
    cars: list[OccupancyItem]


class FinancialCarReport(BaseModel):
    model_config = ConfigDict(json_encoders={Decimal: float})
    car_id: int
    brand: str
    model: str
    rental_revenue: Decimal
    fine_revenue: Decimal
    active_deposits: Decimal
    market_value: Decimal
    profit: Decimal
    payback_percent: Decimal


class FinancialReport(BaseModel):
    model_config = ConfigDict(json_encoders={Decimal: float})
    cars: list[FinancialCarReport]
    rental_revenue_total: Decimal
    fine_revenue_total: Decimal
    active_deposits_total: Decimal
