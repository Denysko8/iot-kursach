from typing import Optional

from fastapi import APIRouter, Depends, Query

from api.dependencies import (
    get_car_service,
    raise_application_error,
    require_admin,
)
from application.car_service import CarService
from application.exceptions import ApplicationError
from models import Client
from schemas import CarCreate, CarOut, CarUpdate


router = APIRouter(prefix="/api/cars", tags=["cars"])


@router.get("", response_model=list[CarOut])
def list_cars(
    status: Optional[str] = Query(default=None),
    brand: Optional[str] = Query(default=None),
    service: CarService = Depends(get_car_service),
):
    return service.list_cars(status=status, brand=brand)


@router.get("/{car_id}", response_model=CarOut)
def get_car(
    car_id: int,
    service: CarService = Depends(get_car_service),
):
    try:
        return service.get_car(car_id)
    except ApplicationError as exc:
        raise raise_application_error(exc)


@router.post("", response_model=CarOut, status_code=201)
def create_car(
    payload: CarCreate,
    service: CarService = Depends(get_car_service),
    _admin: Client = Depends(require_admin),
):
    try:
        return service.create_car(payload)
    except ApplicationError as exc:
        raise raise_application_error(exc)


@router.put("/{car_id}", response_model=CarOut)
def update_car(
    car_id: int,
    payload: CarUpdate,
    service: CarService = Depends(get_car_service),
    _admin: Client = Depends(require_admin),
):
    try:
        return service.update_car(car_id, payload)
    except ApplicationError as exc:
        raise raise_application_error(exc)


@router.delete("/{car_id}", status_code=204)
def delete_car(
    car_id: int,
    service: CarService = Depends(get_car_service),
    _admin: Client = Depends(require_admin),
):
    try:
        service.delete_car(car_id)
        return None
    except ApplicationError as exc:
        raise raise_application_error(exc)
