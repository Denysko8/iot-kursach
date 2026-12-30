import pytest

from application.auth_service import AuthService
from application.exceptions import ConflictError, UnauthorizedError
from infrastructure.repositories import Repositories
from schemas import ClientLogin, ClientRegister
from security import is_password_hash, verify_password


def test_auth_service_registers_and_authenticates_customer(test_database):
    with test_database["session_factory"]() as db:
        service = AuthService(db, Repositories(db))
        registration = ClientRegister(
            full_name="Auth Service Customer",
            address="Service Test Street",
            phone="+380000000221",
            email="service-customer@test.local",
            password="service-test-password",
        )

        result = service.register(registration)
        assert result["message"] == "Реєстрація успішна"
        assert result["access_token"]
        assert result["client"].is_admin is False
        assert is_password_hash(result["client"].password)
        assert verify_password(
            registration.password,
            result["client"].password,
        )

        authenticated = service.login(
            ClientLogin(
                email=registration.email,
                password=registration.password,
            )
        )
        assert authenticated["client"].id == result["client"].id
        assert authenticated["access_token"]


def test_auth_service_rejects_duplicate_registration_and_invalid_login(
    test_database,
):
    with test_database["session_factory"]() as db:
        service = AuthService(db, Repositories(db))
        duplicate = ClientRegister(
            full_name="Duplicate Customer",
            address="Duplicate Test Street",
            phone="+380000000222",
            email="customer@test.local",
            password="service-test-password",
        )

        with pytest.raises(ConflictError, match="вже існує"):
            service.register(duplicate)

        with pytest.raises(UnauthorizedError, match="Невірний email або пароль"):
            service.login(
                ClientLogin(
                    email="customer@test.local",
                    password="incorrect-password",
                )
            )
