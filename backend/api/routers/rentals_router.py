from typing import Optional

from fastapi import APIRouter, Depends, Query

from api.dependencies import (
    get_current_user,
    get_rental_service,
    raise_application_error,
    require_admin,
    require_customer,
)
from application.exceptions import ApplicationError
from application.rental_service import RentalService
from models import Client
from schemas import (
    CostCalculation,
    RentalCreate,
    RentalOut,
    RentalReturn,
)


router = APIRouter(tags=["rentals"])


@router.get("/api/rentals", response_model=list[RentalOut])
def list_rentals(
    client_id: Optional[int] = Query(default=None),
    status: Optional[str] = Query(default=None),
    service: RentalService = Depends(get_rental_service),
    current_user: Client = Depends(get_current_user),
):
    return service.list_rentals(
        current_user,
        client_id=client_id,
        status=status,
    )


@router.post("/api/rentals", response_model=RentalOut, status_code=201)
def create_rental(
    payload: RentalCreate,
    service: RentalService = Depends(get_rental_service),
    current_user: Client = Depends(require_customer),
):
    try:
        return service.create_rental(payload, current_user)
    except ApplicationError as exc:
        raise raise_application_error(exc)


@router.post("/api/rentals/{rental_id}/issue", response_model=RentalOut)
def issue_rental(
    rental_id: int,
    service: RentalService = Depends(get_rental_service),
    current_user: Client = Depends(require_admin),
):
    try:
        return service.issue_rental(rental_id, current_user)
    except ApplicationError as exc:
        raise raise_application_error(exc)


@router.post("/api/rentals/{rental_id}/return", response_model=RentalOut)
def return_rental(
    rental_id: int,
    payload: RentalReturn,
    service: RentalService = Depends(get_rental_service),
    current_user: Client = Depends(require_admin),
):
    try:
        return service.return_rental(rental_id, payload, current_user)
    except ApplicationError as exc:
        raise raise_application_error(exc)


@router.post("/api/cost/calculate", response_model=CostCalculation)
def calculate_cost(
    car_id: int,
    days: int = Query(gt=0),
    service: RentalService = Depends(get_rental_service),
):
    try:
        return service.calculate_cost(car_id, days)
    except ApplicationError as exc:
        raise raise_application_error(exc)
