from fastapi import APIRouter, Depends

from api.dependencies import get_auth_service, raise_application_error
from application.auth_service import AuthService
from application.exceptions import ApplicationError
from schemas import AuthResponse, ClientLogin, ClientRegister


router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=201)
def register(
    payload: ClientRegister,
    service: AuthService = Depends(get_auth_service),
):
    try:
        return service.register(payload)
    except ApplicationError as exc:
        raise raise_application_error(exc)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: ClientLogin,
    service: AuthService = Depends(get_auth_service),
):
    try:
        return service.login(payload)
    except ApplicationError as exc:
        raise raise_application_error(exc)
