import os
from datetime import date, timedelta

from sqlalchemy.orm import Session

from database import Base, engine, SessionLocal
from models import Client, Car, Rental, FinancialTransaction
from infrastructure.repositories import Repositories
from security import hash_password, is_password_hash


def seed_database() -> None:
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    repositories = Repositories(db)
    production_mode = os.getenv("APP_ENV", "development").lower() == "production"
    try:
        existing_clients = repositories.clients.list_all()
        passwords_migrated = False
        for client in existing_clients:
            if not is_password_hash(client.password):
                client.password = hash_password(client.password)
                passwords_migrated = True

        if existing_clients:
            if passwords_migrated:
                db.commit()
            return

        if production_mode:
            admin_password = os.getenv("CAR_RENTAL_ADMIN_PASSWORD")
            if not admin_password or len(admin_password) < 12:
                raise RuntimeError(
                    "Set CAR_RENTAL_ADMIN_PASSWORD to a value of at least 12 characters "
                    "before seeding a production database"
                )
            repositories.clients.add(Client(
                full_name="Адміністратор Системи",
                address="Налаштуйте адресу адміністратора",
                phone="+380000000000",
                email="admin@rent.local",
                password=hash_password(admin_password),
                is_admin=True,
            ))
            db.commit()
            return

        admin = Client(
            full_name="Адміністратор Системи",
            address="м. Київ, вул. Центральна, 1",
            phone="+380500000001",
            email="admin@rent.local",
            password=hash_password("admin123"),
            is_admin=True,
        )
        client_one = Client(
            full_name="Іваненко Іван Іванович",
            address="м. Київ, вул. Хрещатик, 10",
            phone="+380501111111",
            email="ivan@example.com",
            password=hash_password("client123"),
            is_admin=False,
        )
        client_two = Client(
            full_name="Петренко Марія Олександрівна",
            address="м. Львів, вул. Личаківська, 25",
            phone="+380502222222",
            email="maria@example.com",
            password=hash_password("client123"),
            is_admin=False,
        )
        repositories.clients.add_many([admin, client_one, client_two])
        db.flush()

        cars = [
            Car(brand="Toyota", model="Camry", car_type="Sedan", release_year=2024,
                market_value=1250000, daily_rate=1800, deposit_amount=15000, status="available"),
            Car(brand="Volkswagen", model="Tiguan", car_type="SUV", release_year=2022,
                market_value=980000, daily_rate=1600, deposit_amount=12000, status="rented"),
            Car(brand="Skoda", model="Octavia", car_type="Hatchback", release_year=2021,
                market_value=720000, daily_rate=1200, deposit_amount=9000, status="available"),
            Car(brand="BMW", model="X5", car_type="SUV", release_year=2023,
                market_value=2100000, daily_rate=2800, deposit_amount=25000, status="maintenance"),
            Car(brand="Renault", model="Megane", car_type="Sedan", release_year=2018,
                market_value=480000, daily_rate=900, deposit_amount=7000, status="available"),
            Car(brand="Ford", model="Transit", car_type="Van", release_year=2020,
                market_value=850000, daily_rate=1400, deposit_amount=10000, status="available"),
        ]
        repositories.cars.add_many(cars)
        db.flush()

        today = date.today()
        completed = Rental(
            client_id=client_one.id,
            car_id=cars[0].id,
            issue_date=today - timedelta(days=30),
            expected_return_date=today - timedelta(days=23),
            actual_return_date=today - timedelta(days=23),
            deposit_paid=cars[0].deposit_amount,
            deposit_returned=True,
            base_cost=9500,
            fine_amount=0,
            total_cost=9500,
            status="completed",
        )
        fined = Rental(
            client_id=client_two.id,
            car_id=cars[2].id,
            issue_date=today - timedelta(days=20),
            expected_return_date=today - timedelta(days=14),
            actual_return_date=today - timedelta(days=13),
            deposit_paid=cars[2].deposit_amount,
            deposit_returned=True,
            base_cost=7200,
            fine_amount=2300,
            total_cost=9500,
            status="fined",
        )
        active = Rental(
            client_id=client_one.id,
            car_id=cars[1].id,
            issue_date=today - timedelta(days=3),
            expected_return_date=today + timedelta(days=4),
            actual_return_date=None,
            deposit_paid=cars[1].deposit_amount,
            deposit_returned=False,
            base_cost=11200,
            fine_amount=0,
            total_cost=11200,
            status="active",
        )
        pending = Rental(
            client_id=client_two.id,
            car_id=cars[5].id,
            issue_date=today + timedelta(days=2),
            expected_return_date=today + timedelta(days=9),
            actual_return_date=None,
            deposit_paid=0,
            deposit_returned=False,
            base_cost=8820,
            fine_amount=0,
            total_cost=8820,
            status="pending",
        )
        repositories.rentals.add_many([completed, fined, active, pending])
        db.flush()

        repositories.transactions.add_many([
            FinancialTransaction(rental_id=completed.id, type="deposit_in",
                                 amount=cars[0].deposit_amount, description="Тестова прийнята застава"),
            FinancialTransaction(rental_id=completed.id, type="rental_payment",
                                 amount=9500, description="Оплата тестової оренди"),
            FinancialTransaction(rental_id=completed.id, type="deposit_out",
                                 amount=cars[0].deposit_amount, description="Повернення застави"),
            FinancialTransaction(rental_id=fined.id, type="deposit_in",
                                 amount=cars[2].deposit_amount, description="Тестова прийнята застава"),
            FinancialTransaction(rental_id=fined.id, type="rental_payment",
                                 amount=7200, description="Оплата тестової оренди"),
            FinancialTransaction(rental_id=fined.id, type="fine_payment",
                                 amount=2300, description="Штраф за прострочення та пошкодження"),
            FinancialTransaction(rental_id=fined.id, type="deposit_out",
                                 amount=cars[2].deposit_amount, description="Повернення застави"),
            FinancialTransaction(rental_id=active.id, type="deposit_in",
                                 amount=cars[1].deposit_amount, description="Прийнята застава активної угоди"),
        ])
        db.commit()
    finally:
        db.close()
