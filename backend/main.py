from datetime import date, timedelta
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import Client, Car, Rental
from schemas import (
    AuthResponse, CarCreate, CarOut, CarUpdate, ClientLogin, ClientOut,
    ClientRegister, CostCalculation, FinancialReport, FinancialCarReport,
    OccupancyItem, OccupancyReport, OccupancySummary, RentalCreate,
    RentalOut, RentalReturn,
)
from repositories import Repositories
from seed import seed_database
from security import create_access_token, get_token_subject, hash_password, verify_password
from domain.pricing_strategy import VehicleAgeAndTermPricingStrategy
from domain.observers import FinancialAuditObserver, CarStatusObserver
from domain.rental_state import RentalContext


app = FastAPI(
    title="Car Rental Management API",
    description="REST API системи прокату та фінансового обліку автомобілів",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

bearer_scheme = HTTPBearer(auto_error=False)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    seed_database()


def get_repositories(db: Session = Depends(get_db)) -> Repositories:
    return Repositories(db)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    repositories: Repositories = Depends(get_repositories),
) -> Client:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Потрібна авторизація",
            headers={"WWW-Authenticate": "Bearer"},
        )

    client_id = get_token_subject(credentials.credentials)
    if client_id is None:
        raise HTTPException(
            status_code=401,
            detail="Недійсний або прострочений токен",
            headers={"WWW-Authenticate": "Bearer"},
        )

    client = repositories.clients.get_by_id(client_id)
    if not client:
        raise HTTPException(
            status_code=401,
            detail="Обліковий запис не знайдено",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return client


def require_admin(current_user: Client = Depends(get_current_user)) -> Client:
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Потрібні права адміністратора")
    return current_user


def require_customer(current_user: Client = Depends(get_current_user)) -> Client:
    if current_user.is_admin:
        raise HTTPException(status_code=403, detail="Операція доступна лише клієнту")
    return current_user


@app.post("/api/auth/register", response_model=AuthResponse, status_code=201)
def register(
    payload: ClientRegister,
    db: Session = Depends(get_db),
    repositories: Repositories = Depends(get_repositories),
):
    if repositories.clients.email_or_phone_exists(str(payload.email), payload.phone):
        raise HTTPException(status_code=409, detail="Клієнт з таким email або телефоном вже існує")

    client = Client(
        full_name=payload.full_name,
        address=payload.address,
        phone=payload.phone,
        email=str(payload.email),
        password=hash_password(payload.password),
        is_admin=False,
    )
    repositories.clients.add(client)
    db.commit()
    db.refresh(client)
    return {
        "message": "Реєстрація успішна",
        "client": client,
        "access_token": create_access_token(client.id),
    }


@app.post("/api/auth/login", response_model=AuthResponse)
def login(
    payload: ClientLogin,
    repositories: Repositories = Depends(get_repositories),
):
    client = repositories.clients.get_by_email(str(payload.email))
    if not client or not verify_password(payload.password, client.password):
        raise HTTPException(status_code=401, detail="Невірний email або пароль")
    return {
        "message": "Вхід успішний",
        "client": client,
        "access_token": create_access_token(client.id),
    }


@app.get("/api/cars", response_model=list[CarOut])
def list_cars(
    status: Optional[str] = Query(default=None),
    brand: Optional[str] = Query(default=None),
    repositories: Repositories = Depends(get_repositories),
):
    return repositories.cars.list_all(status=status, brand=brand)


@app.get("/api/cars/{car_id}", response_model=CarOut)
def get_car(
    car_id: int,
    repositories: Repositories = Depends(get_repositories),
):
    car = repositories.cars.get_by_id(car_id)
    if not car:
        raise HTTPException(status_code=404, detail="Автомобіль не знайдено")
    return car


@app.post("/api/cars", response_model=CarOut, status_code=201)
def create_car(
    payload: CarCreate,
    db: Session = Depends(get_db),
    repositories: Repositories = Depends(get_repositories),
    _admin: Client = Depends(require_admin),
):
    car = Car(**payload.model_dump())
    repositories.cars.add(car)
    db.commit()
    db.refresh(car)
    return car


@app.put("/api/cars/{car_id}", response_model=CarOut)
def update_car(
    car_id: int,
    payload: CarUpdate,
    db: Session = Depends(get_db),
    repositories: Repositories = Depends(get_repositories),
    _admin: Client = Depends(require_admin),
):
    car = repositories.cars.get_by_id(car_id)
    if not car:
        raise HTTPException(status_code=404, detail="Автомобіль не знайдено")

    changes = payload.model_dump(exclude_unset=True)
    if "status" in changes and changes["status"] not in {"available", "rented", "maintenance"}:
        raise HTTPException(status_code=422, detail="Неприпустимий статус автомобіля")
    for field, value in changes.items():
        setattr(car, field, value)
    db.commit()
    db.refresh(car)
    return car


@app.delete("/api/cars/{car_id}", status_code=204)
def delete_car(
    car_id: int,
    db: Session = Depends(get_db),
    repositories: Repositories = Depends(get_repositories),
    _admin: Client = Depends(require_admin),
):
    car = repositories.cars.get_by_id(car_id)
    if not car:
        raise HTTPException(status_code=404, detail="Автомобіль не знайдено")
    if repositories.cars.has_rentals(car_id):
        raise HTTPException(status_code=409, detail="Автомобіль має угоди і не може бути видалений")
    repositories.cars.delete(car)
    db.commit()
    return None


@app.get("/api/rentals", response_model=list[RentalOut])
def list_rentals(
    client_id: Optional[int] = Query(default=None),
    status: Optional[str] = Query(default=None),
    repositories: Repositories = Depends(get_repositories),
    current_user: Client = Depends(get_current_user),
):
    if not current_user.is_admin:
        client_id = current_user.id
    return repositories.rentals.list_all(client_id=client_id, status=status)


@app.post("/api/rentals", response_model=RentalOut, status_code=201)
def create_rental(
    payload: RentalCreate,
    db: Session = Depends(get_db),
    repositories: Repositories = Depends(get_repositories),
    current_user: Client = Depends(require_customer),
):
    car = repositories.cars.get_by_id(payload.car_id)
    if not car:
        raise HTTPException(status_code=404, detail="Автомобіль не знайдено")
    if payload.issue_date < date.today():
        raise HTTPException(status_code=422, detail="Дата видачі не може бути в минулому")
    if payload.expected_return_date < payload.issue_date:
        raise HTTPException(status_code=422, detail="Дата повернення раніше дати видачі")

    days = (payload.expected_return_date - payload.issue_date).days
    if days < 1:
        raise HTTPException(status_code=422, detail="Термін прокату має бути хоча б одна доба")

    overlapping_rental = repositories.rentals.find_overlap(
        car_id=car.id,
        issue_date=payload.issue_date,
        expected_return_date=payload.expected_return_date,
    )
    if overlapping_rental:
        raise HTTPException(
            status_code=409,
            detail="На цей автомобіль уже є заявка або угода на обрані дати",
        )
    if car.status != "available":
        raise HTTPException(status_code=409, detail="Автомобіль зараз недоступний")

    strategy = VehicleAgeAndTermPricingStrategy()
    base_cost = strategy.calculate_base_cost(car, days)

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
    repositories.rentals.add(rental)
    db.commit()
    db.refresh(rental)
    return rental


@app.post("/api/rentals/{rental_id}/issue", response_model=RentalOut)
def issue_rental(
    rental_id: int,
    db: Session = Depends(get_db),
    repositories: Repositories = Depends(get_repositories),
    _admin: Client = Depends(require_admin),
):
    rental = repositories.rentals.get_by_id(rental_id)
    if not rental:
        raise HTTPException(status_code=404, detail="Угоду не знайдено")

    context = RentalContext(rental)
    context.attach(FinancialAuditObserver(repositories.transactions))
    context.attach(CarStatusObserver())
    try:
        context.issue_car()
        db.commit()
        db.refresh(rental)
        return rental
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc))


@app.post("/api/rentals/{rental_id}/return", response_model=RentalOut)
def return_rental(
    rental_id: int,
    payload: RentalReturn,
    db: Session = Depends(get_db),
    repositories: Repositories = Depends(get_repositories),
    _admin: Client = Depends(require_admin),
):
    rental = repositories.rentals.get_by_id(rental_id)
    if not rental:
        raise HTTPException(status_code=404, detail="Угоду не знайдено")
    if payload.actual_return_date < rental.issue_date:
        raise HTTPException(status_code=422, detail="Фактична дата повернення раніше дати видачі")

    context = RentalContext(rental)
    context.attach(FinancialAuditObserver(repositories.transactions))
    context.attach(CarStatusObserver())
    try:
        context.return_car(payload.actual_return_date, payload.is_damaged, payload.damage_fee)
        db.commit()
        db.refresh(rental)
        return rental
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc))


@app.post("/api/cost/calculate", response_model=CostCalculation)
def calculate_cost(
    car_id: int,
    days: int = Query(gt=0),
    repositories: Repositories = Depends(get_repositories),
):
    car = repositories.cars.get_by_id(car_id)
    if not car:
        raise HTTPException(status_code=404, detail="Автомобіль не знайдено")
    base_cost = VehicleAgeAndTermPricingStrategy().calculate_base_cost(car, days)
    return {
        "car_id": car.id,
        "days": days,
        "base_cost": base_cost,
        "deposit_amount": car.deposit_amount,
        "daily_rate": car.daily_rate,
    }


def _rental_days_in_period(
    rentals: list[Rental],
    period_start: date,
    period_end: date,
    today: date,
) -> int:
    period_end_exclusive = period_end + timedelta(days=1)
    occupied_intervals = []

    for rental in rentals:
        rental_end = rental.actual_return_date or rental.expected_return_date
        if rental.status == "active" and rental.actual_return_date is None:
            rental_end = max(rental_end, today + timedelta(days=1))

        interval_start = max(rental.issue_date, period_start)
        interval_end = min(rental_end, period_end_exclusive)
        if interval_start < interval_end:
            occupied_intervals.append((interval_start, interval_end))

    occupied_intervals.sort()
    occupied_days = 0
    merged_start = None
    merged_end = None
    for interval_start, interval_end in occupied_intervals:
        if merged_end is None:
            merged_start, merged_end = interval_start, interval_end
        elif interval_start <= merged_end:
            merged_end = max(merged_end, interval_end)
        else:
            occupied_days += (merged_end - merged_start).days
            merged_start, merged_end = interval_start, interval_end

    if merged_start is not None and merged_end is not None:
        occupied_days += (merged_end - merged_start).days
    return occupied_days


@app.get("/api/reports/occupancy", response_model=OccupancyReport)
def occupancy_report(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    repositories: Repositories = Depends(get_repositories),
    _admin: Client = Depends(require_admin),
):
    today = date.today()
    if start_date is None and end_date is None:
        start_date = today.replace(day=1)
        end_date = today
    elif start_date is None or end_date is None:
        raise HTTPException(
            status_code=422,
            detail="Потрібно вказати і початкову, і кінцеву дату звіту",
        )
    if end_date < start_date:
        raise HTTPException(
            status_code=422,
            detail="Кінцева дата звіту не може бути раніше початкової",
        )

    period_days = (end_date - start_date).days + 1
    cars = repositories.cars.list_all(include_rentals=True)
    items = []
    summary = {
        "total_cars": len(cars),
        "available": 0,
        "rented": 0,
        "maintenance": 0,
    }

    for car in cars:
        if car.status in summary:
            summary[car.status] += 1
        rental_count = len(car.rentals)
        active_rental_count = sum(
            1 for rental in car.rentals
            if rental.status in {"pending", "active"}
        )
        active_returns = []
        for rental in car.rentals:
            if rental.status in {"pending", "active"}:
                active_returns.append(rental.expected_return_date)
        period_rented_days = _rental_days_in_period(
            car.rentals,
            start_date,
            end_date,
            today,
        )
        expected_free_date = max(active_returns) if active_returns else None
        items.append(OccupancyItem(
            car_id=car.id,
            brand=car.brand,
            model=car.model,
            status=car.status,
            rental_count=rental_count,
            active_rental_count=active_rental_count,
            period_rented_days=period_rented_days,
            expected_free_date=expected_free_date,
        ))

    occupied_car_days = sum(item.period_rented_days for item in items)
    fleet_capacity_car_days = len(cars) * period_days
    utilization_percent = round(
        occupied_car_days / fleet_capacity_car_days * 100
        if fleet_capacity_car_days
        else 0,
        2,
    )
    summary.update({
        "period_start": start_date,
        "period_end": end_date,
        "period_days": period_days,
        "occupied_car_days": occupied_car_days,
        "fleet_capacity_car_days": fleet_capacity_car_days,
        "utilization_percent": utilization_percent,
    })

    return {"summary": OccupancySummary(**summary), "cars": items}


@app.get("/api/reports/financial", response_model=FinancialReport)
def financial_report(
    repositories: Repositories = Depends(get_repositories),
    _admin: Client = Depends(require_admin),
):
    cars = repositories.cars.list_all(include_rentals=True)
    reports = []
    rental_revenue_total = 0.0
    fine_revenue_total = 0.0
    active_deposits_total = 0.0

    for car in cars:
        rental_revenue = round(sum(
            rental.base_cost for rental in car.rentals
            if rental.status in {"completed", "fined"}
        ), 2)
        fine_revenue = round(sum(rental.fine_amount for rental in car.rentals), 2)
        active_deposits = round(sum(
            rental.deposit_paid for rental in car.rentals
            if rental.status in {"pending", "active"} and not rental.deposit_returned
        ), 2)
        profit = round(rental_revenue + fine_revenue - car.market_value, 2)
        payback = round(
            ((rental_revenue + fine_revenue) / car.market_value * 100) if car.market_value else 0,
            2,
        )

        reports.append(FinancialCarReport(
            car_id=car.id,
            brand=car.brand,
            model=car.model,
            rental_revenue=rental_revenue,
            fine_revenue=fine_revenue,
            active_deposits=active_deposits,
            market_value=car.market_value,
            profit=profit,
            payback_percent=payback,
        ))
        rental_revenue_total += rental_revenue
        fine_revenue_total += fine_revenue
        active_deposits_total += active_deposits

    return {
        "cars": reports,
        "rental_revenue_total": round(rental_revenue_total, 2),
        "fine_revenue_total": round(fine_revenue_total, 2),
        "active_deposits_total": round(active_deposits_total, 2),
    }
