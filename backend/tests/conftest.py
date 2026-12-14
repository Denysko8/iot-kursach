from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app
from models import Car, Client
from security import hash_password


@pytest.fixture
def test_database():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with testing_session() as db:
        admin = Client(
            full_name="Test Admin",
            address="Admin Test Street",
            phone="+380000000001",
            email="admin@test.local",
            password=hash_password("admin-test-password"),
            is_admin=True,
        )
        customer = Client(
            full_name="Test Customer",
            address="Customer Test Street",
            phone="+380000000002",
            email="customer@test.local",
            password=hash_password("customer-test-password"),
            is_admin=False,
        )
        other_customer = Client(
            full_name="Other Customer",
            address="Other Test Street",
            phone="+380000000003",
            email="other@test.local",
            password=hash_password("other-test-password"),
            is_admin=False,
        )
        db.add_all([admin, customer, other_customer])
        db.flush()

        current_year = date.today().year
        new_car = Car(
            brand="Test",
            model="New",
            car_type="Sedan",
            release_year=current_year,
            market_value=10000,
            daily_rate=1000,
            deposit_amount=3000,
            status="available",
        )
        old_car = Car(
            brand="Test",
            model="Old",
            car_type="Hatchback",
            release_year=current_year - 10,
            market_value=5000,
            daily_rate=2000,
            deposit_amount=1500,
            status="available",
        )
        db.add_all([new_car, old_car])
        db.commit()
        identifiers = {
            "admin_id": admin.id,
            "customer_id": customer.id,
            "other_customer_id": other_customer.id,
            "new_car_id": new_car.id,
            "old_car_id": old_car.id,
        }

    try:
        yield {"session_factory": testing_session, "ids": identifiers}
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def api_client(test_database):
    startup_handlers = app.router.on_startup[:]
    app.router.on_startup.clear()
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.router.on_startup[:] = startup_handlers
