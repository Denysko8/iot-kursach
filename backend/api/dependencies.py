from typing import Optional

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from application.car_service import CarService
from application.auth_service import AuthService
from application.client_service import ClientService
from application.rental_service import RentalService
from application.report_service import ReportService
from database import get_db
from infrastructure.repositories import Repositories
from domain.pricing_strategy import (
    IPricingStrategy,
    VehicleAgeAndTermPricingStrategy,
)
from models import Client
from security import get_token_subject


bearer_scheme = HTTPBearer(auto_error=False)


def get_repositories(db: Session = Depends(get_db)) -> Repositories:
    return Repositories(db)


def get_pricing_strategy() -> IPricingStrategy:
    return VehicleAgeAndTermPricingStrategy()


def get_rental_service(
    db: Session = Depends(get_db),
    repositories: Repositories = Depends(get_repositories),
    pricing_strategy: IPricingStrategy = Depends(get_pricing_strategy),
) -> RentalService:
    return RentalService(db, repositories, pricing_strategy)


def get_auth_service(
    db: Session = Depends(get_db),
    repositories: Repositories = Depends(get_repositories),
) -> AuthService:
    return AuthService(db, repositories)


def get_report_service(
    repositories: Repositories = Depends(get_repositories),
) -> ReportService:
    return ReportService(repositories)


def get_car_service(
    db: Session = Depends(get_db),
    repositories: Repositories = Depends(get_repositories),
) -> CarService:
    return CarService(db, repositories)


def get_client_service(
    repositories: Repositories = Depends(get_repositories),
) -> ClientService:
    return ClientService(repositories)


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
        raise HTTPException(
            status_code=403,
            detail="Потрібні права адміністратора",
        )
    return current_user


def require_customer(current_user: Client = Depends(get_current_user)) -> Client:
    if current_user.is_admin:
        raise HTTPException(
            status_code=403,
            detail="Операція доступна лише клієнту",
        )
    return current_user


def raise_application_error(exc) -> HTTPException:
    from application.exceptions import (
        ConflictError,
        ForbiddenError,
        NotFoundError,
        UnauthorizedError,
        ValidationError,
    )

    if isinstance(exc, NotFoundError):
        status_code = 404
    elif isinstance(exc, ConflictError):
        status_code = 409
    elif isinstance(exc, ForbiddenError):
        status_code = 403
    elif isinstance(exc, UnauthorizedError):
        status_code = 401
    elif isinstance(exc, ValidationError):
        status_code = 422
    else:
        status_code = 500
    return HTTPException(status_code=status_code, detail=str(exc))
