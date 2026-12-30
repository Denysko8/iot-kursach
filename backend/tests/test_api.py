from datetime import date, timedelta

from models import Car, Client, FinancialTransaction, Rental
from security import is_password_hash, verify_password


def login(api_client, email, password):
    response = api_client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()


def auth_headers(auth_response):
    return {"Authorization": f"Bearer {auth_response['access_token']}"}


def add_pending_rental(test_database, *, car_id, base_cost):
    ids = test_database["ids"]
    start_date = date.today()
    with test_database["session_factory"]() as db:
        rental = Rental(
            client_id=ids["customer_id"],
            car_id=car_id,
            issue_date=start_date,
            expected_return_date=start_date + timedelta(days=2),
            deposit_paid=0,
            deposit_returned=False,
            base_cost=base_cost,
            fine_amount=0,
            total_cost=base_cost,
            status="pending",
        )
        db.add(rental)
        db.commit()
        return rental.id


def test_register_hashes_password_and_returns_access_token(api_client, test_database):
    response = api_client.post(
        "/api/auth/register",
        json={
            "full_name": "New Test Customer",
            "address": "New Test Street",
            "phone": "+380000000004",
            "email": "new-customer@test.local",
            "password": "new-secure-password",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]

    with test_database["session_factory"]() as db:
        customer = db.query(Client).filter(
            Client.email == "new-customer@test.local"
        ).one()
        assert is_password_hash(customer.password)
        assert customer.password != "new-secure-password"
        assert verify_password("new-secure-password", customer.password)

    bad_login = api_client.post(
        "/api/auth/login",
        json={"email": "new-customer@test.local", "password": "incorrect-password"},
    )
    assert bad_login.status_code == 401


def test_pricing_calculation_applies_age_and_term_coefficients(api_client, test_database):
    ids = test_database["ids"]

    new_car_result = api_client.post(
        f"/api/cost/calculate?car_id={ids['new_car_id']}&days=14"
    )
    old_car_result = api_client.post(
        f"/api/cost/calculate?car_id={ids['old_car_id']}&days=7"
    )

    assert new_car_result.status_code == 200
    assert new_car_result.json()["base_cost"] == 12880.0
    assert new_car_result.json()["deposit_amount"] == 3000.0
    assert old_car_result.status_code == 200
    assert old_car_result.json()["base_cost"] == 10710.0


def test_customer_cannot_access_admin_routes_or_other_customers_rentals(
    api_client, test_database
):
    ids = test_database["ids"]
    customer_login = login(api_client, "customer@test.local", "customer-test-password")
    admin_login = login(api_client, "admin@test.local", "admin-test-password")
    customer_headers = auth_headers(customer_login)
    admin_headers = auth_headers(admin_login)

    assert api_client.get("/api/rentals").status_code == 401
    assert api_client.get(
        "/api/reports/financial",
        headers=customer_headers,
    ).status_code == 403
    assert api_client.post(
        "/api/cars",
        headers=customer_headers,
        json={},
    ).status_code == 403
    assert api_client.get(
        "/api/reports/financial",
        headers=admin_headers,
    ).status_code == 200

    with test_database["session_factory"]() as db:
        other_rental = Rental(
            client_id=ids["other_customer_id"],
            car_id=ids["old_car_id"],
            issue_date=date.today(),
            expected_return_date=date.today() + timedelta(days=1),
            deposit_paid=0,
            deposit_returned=False,
            base_cost=100,
            fine_amount=0,
            total_cost=100,
            status="pending",
        )
        db.add(other_rental)
        db.commit()

    created = api_client.post(
        "/api/rentals",
        headers=customer_headers,
        json={
            "client_id": ids["other_customer_id"],
            "car_id": ids["new_car_id"],
            "issue_date": date.today().isoformat(),
            "expected_return_date": (date.today() + timedelta(days=2)).isoformat(),
        },
    )
    assert created.status_code == 201
    assert created.json()["client_id"] == ids["customer_id"]
    assert api_client.post(
        f"/api/rentals/{created.json()['id']}/issue",
        headers=customer_headers,
    ).status_code == 403

    own_rentals = api_client.get(
        f"/api/rentals?client_id={ids['other_customer_id']}",
        headers=customer_headers,
    )
    assert own_rentals.status_code == 200
    assert all(
        rental["client_id"] == ids["customer_id"]
        for rental in own_rentals.json()
    )


def test_admin_client_list_is_protected_and_excludes_admin_accounts(api_client):
    admin_headers = auth_headers(
        login(api_client, "admin@test.local", "admin-test-password")
    )
    customer_headers = auth_headers(
        login(api_client, "customer@test.local", "customer-test-password")
    )

    assert api_client.get("/api/clients").status_code == 401
    assert api_client.get(
        "/api/clients",
        headers=customer_headers,
    ).status_code == 403

    response = api_client.get("/api/clients", headers=admin_headers)
    assert response.status_code == 200
    clients = response.json()
    assert len(clients) == 2
    assert all(client["email"] != "admin@test.local" for client in clients)
    assert all(
        set(client) == {"id", "full_name", "address", "phone", "email"}
        for client in clients
    )
    assert all("password" not in client for client in clients)


def test_rejects_overlapping_bookings_but_allows_back_to_back_dates(
    api_client, test_database
):
    ids = test_database["ids"]
    customer_headers = auth_headers(
        login(api_client, "customer@test.local", "customer-test-password")
    )
    existing_start = date.today() + timedelta(days=3)
    existing_end = existing_start + timedelta(days=3)

    with test_database["session_factory"]() as db:
        db.add(Rental(
            client_id=ids["other_customer_id"],
            car_id=ids["new_car_id"],
            issue_date=existing_start,
            expected_return_date=existing_end,
            deposit_paid=0,
            deposit_returned=False,
            base_cost=3000,
            fine_amount=0,
            total_cost=3000,
            status="pending",
        ))
        db.commit()

    overlapping = api_client.post(
        "/api/rentals",
        headers=customer_headers,
        json={
            "car_id": ids["new_car_id"],
            "issue_date": (existing_end - timedelta(days=1)).isoformat(),
            "expected_return_date": (existing_end + timedelta(days=2)).isoformat(),
        },
    )
    assert overlapping.status_code == 409
    assert "обрані дати" in overlapping.json()["detail"]

    back_to_back = api_client.post(
        "/api/rentals",
        headers=customer_headers,
        json={
            "car_id": ids["new_car_id"],
            "issue_date": existing_end.isoformat(),
            "expected_return_date": (existing_end + timedelta(days=2)).isoformat(),
        },
    )
    assert back_to_back.status_code == 201

    past_booking = api_client.post(
        "/api/rentals",
        headers=customer_headers,
        json={
            "car_id": ids["old_car_id"],
            "issue_date": (date.today() - timedelta(days=1)).isoformat(),
            "expected_return_date": date.today().isoformat(),
        },
    )
    assert past_booking.status_code == 422


def test_issue_and_on_time_return_record_deposit_and_release_car(
    api_client, test_database
):
    ids = test_database["ids"]
    admin_headers = auth_headers(
        login(api_client, "admin@test.local", "admin-test-password")
    )
    rental_id = add_pending_rental(
        test_database,
        car_id=ids["new_car_id"],
        base_cost=2300,
    )

    issued = api_client.post(
        f"/api/rentals/{rental_id}/issue",
        headers=admin_headers,
    )
    assert issued.status_code == 200
    assert issued.json()["status"] == "active"
    assert issued.json()["deposit_paid"] == 3000
    assert issued.json()["deposit_returned"] is False

    actual_return = date.today() + timedelta(days=2)
    returned = api_client.post(
        f"/api/rentals/{rental_id}/return",
        headers=admin_headers,
        json={
            "actual_return_date": actual_return.isoformat(),
            "is_damaged": False,
            "damage_fee": 0,
        },
    )
    assert returned.status_code == 200
    assert returned.json()["status"] == "completed"
    assert returned.json()["fine_amount"] == 0
    assert returned.json()["total_cost"] == 2300
    assert returned.json()["deposit_returned"] is True

    with test_database["session_factory"]() as db:
        rental = db.query(Rental).filter(Rental.id == rental_id).one()
        assert rental.car.status == "available"
        transactions = db.query(FinancialTransaction).filter(
            FinancialTransaction.rental_id == rental_id
        ).all()
        assert {transaction.type for transaction in transactions} == {
            "deposit_in",
            "rental_payment",
            "deposit_out",
        }
        deposit_return = next(
            transaction for transaction in transactions
            if transaction.type == "deposit_out"
        )
        assert deposit_return.amount == 3000


def test_late_and_damaged_return_calculates_fines_and_returns_full_deposit(
    api_client, test_database
):
    ids = test_database["ids"]
    admin_headers = auth_headers(
        login(api_client, "admin@test.local", "admin-test-password")
    )
    rental_id = add_pending_rental(
        test_database,
        car_id=ids["new_car_id"],
        base_cost=2300,
    )
    issued = api_client.post(
        f"/api/rentals/{rental_id}/issue",
        headers=admin_headers,
    )
    assert issued.status_code == 200

    returned = api_client.post(
        f"/api/rentals/{rental_id}/return",
        headers=admin_headers,
        json={
            "actual_return_date": (date.today() + timedelta(days=4)).isoformat(),
            "is_damaged": True,
            "damage_fee": 500,
        },
    )
    assert returned.status_code == 200
    assert returned.json()["status"] == "fined"
    assert returned.json()["fine_amount"] == 3500
    assert returned.json()["total_cost"] == 5800
    assert returned.json()["deposit_paid"] == 3000
    assert returned.json()["deposit_returned"] is True

    with test_database["session_factory"]() as db:
        rental = db.query(Rental).filter(Rental.id == rental_id).one()
        assert rental.car.status == "available"
        transactions = db.query(FinancialTransaction).filter(
            FinancialTransaction.rental_id == rental_id
        ).all()
        fine_payment = next(
            transaction for transaction in transactions
            if transaction.type == "fine_payment"
        )
        assert fine_payment.amount == 3500
        assert any(
            transaction.type == "deposit_out" and transaction.amount == 3000
            for transaction in transactions
        )


def test_occupancy_and_financial_reports_include_expected_values(
    api_client, test_database
):
    ids = test_database["ids"]
    today = date.today()
    with test_database["session_factory"]() as db:
        completed_rental = Rental(
            client_id=ids["customer_id"],
            car_id=ids["new_car_id"],
            issue_date=today - timedelta(days=10),
            expected_return_date=today - timedelta(days=8),
            actual_return_date=today - timedelta(days=8),
            deposit_paid=3000,
            deposit_returned=True,
            base_cost=2500,
            fine_amount=250,
            total_cost=2750,
            status="fined",
        )
        active_rental = Rental(
            client_id=ids["customer_id"],
            car_id=ids["old_car_id"],
            issue_date=today - timedelta(days=2),
            expected_return_date=today + timedelta(days=3),
            actual_return_date=None,
            deposit_paid=1500,
            deposit_returned=False,
            base_cost=3000,
            fine_amount=0,
            total_cost=3000,
            status="active",
        )
        overlapping_history = Rental(
            client_id=ids["other_customer_id"],
            car_id=ids["new_car_id"],
            issue_date=today - timedelta(days=9),
            expected_return_date=today - timedelta(days=7),
            actual_return_date=today - timedelta(days=7),
            deposit_paid=0,
            deposit_returned=True,
            base_cost=0,
            fine_amount=0,
            total_cost=0,
            status="completed",
        )
        db.add_all([completed_rental, active_rental, overlapping_history])
        db.query(Car).filter(Car.id == ids["old_car_id"]).one().status = "rented"
        db.commit()

    admin_headers = auth_headers(
        login(api_client, "admin@test.local", "admin-test-password")
    )
    occupancy = api_client.get(
        f"/api/reports/occupancy?start_date={today - timedelta(days=10)}&end_date={today}",
        headers=admin_headers,
    )
    financial = api_client.get(
        "/api/reports/financial",
        headers=admin_headers,
    )

    assert occupancy.status_code == 200
    occupancy_data = occupancy.json()
    summary = occupancy_data["summary"]
    assert summary["total_cars"] == 2
    assert summary["available"] == 1
    assert summary["rented"] == 1
    assert summary["maintenance"] == 0
    assert summary["period_start"] == (today - timedelta(days=10)).isoformat()
    assert summary["period_end"] == today.isoformat()
    assert summary["period_days"] == 11
    assert summary["occupied_car_days"] == 6
    assert summary["fleet_capacity_car_days"] == 22
    assert summary["utilization_percent"] == 27.27
    active_car = next(
        car for car in occupancy_data["cars"]
        if car["car_id"] == ids["old_car_id"]
    )
    assert active_car["active_rental_count"] == 1
    assert active_car["period_rented_days"] == 3
    assert active_car["expected_free_date"] == (today + timedelta(days=3)).isoformat()
    historical_car = next(
        car for car in occupancy_data["cars"]
        if car["car_id"] == ids["new_car_id"]
    )
    assert historical_car["period_rented_days"] == 3

    assert financial.status_code == 200
    financial_data = financial.json()
    assert financial_data["rental_revenue_total"] == 2500
    assert financial_data["fine_revenue_total"] == 250
    assert financial_data["active_deposits_total"] == 1500
    revenue_car = next(
        car for car in financial_data["cars"]
        if car["car_id"] == ids["new_car_id"]
    )
    assert revenue_car["rental_revenue"] == 2500
    assert revenue_car["fine_revenue"] == 250
    assert revenue_car["profit"] == -7250
    assert revenue_car["payback_percent"] == 27.5

    default_period = api_client.get(
        "/api/reports/occupancy",
        headers=admin_headers,
    )
    assert default_period.status_code == 200
    assert default_period.json()["summary"]["period_start"] == (
        today.replace(day=1).isoformat()
    )
    assert default_period.json()["summary"]["period_end"] == today.isoformat()

    incomplete_period = api_client.get(
        f"/api/reports/occupancy?start_date={today}",
        headers=admin_headers,
    )
    reversed_period = api_client.get(
        f"/api/reports/occupancy?start_date={today}&end_date={today - timedelta(days=1)}",
        headers=admin_headers,
    )
    assert incomplete_period.status_code == 422
    assert reversed_period.status_code == 422
