from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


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
    market_value: float = Field(gt=0)
    daily_rate: float = Field(gt=0)
    deposit_amount: float = Field(gt=0)


class CarCreate(CarBase):
    pass


class CarUpdate(BaseModel):
    brand: Optional[str] = Field(default=None, min_length=1, max_length=100)
    model: Optional[str] = Field(default=None, min_length=1, max_length=100)
    car_type: Optional[str] = Field(default=None, min_length=1, max_length=50)
    release_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    market_value: Optional[float] = Field(default=None, gt=0)
    daily_rate: Optional[float] = Field(default=None, gt=0)
    deposit_amount: Optional[float] = Field(default=None, gt=0)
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
    damage_fee: float = Field(default=0, ge=0)


class RentalOut(ORMModel):
    id: int
    client_id: int
    car_id: int
    issue_date: date
    expected_return_date: date
    actual_return_date: Optional[date] = None
    deposit_paid: float
    deposit_returned: bool
    base_cost: float
    fine_amount: float
    total_cost: float
    status: str
    client: Optional[ClientOut] = None
    car: Optional[CarOut] = None


class CostCalculation(BaseModel):
    car_id: int
    days: int = Field(gt=0)
    base_cost: float
    deposit_amount: float
    daily_rate: float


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
    car_id: int
    brand: str
    model: str
    rental_revenue: float
    fine_revenue: float
    active_deposits: float
    market_value: float
    profit: float
    payback_percent: float


class FinancialReport(BaseModel):
    cars: list[FinancialCarReport]
    rental_revenue_total: float
    fine_revenue_total: float
    active_deposits_total: float
