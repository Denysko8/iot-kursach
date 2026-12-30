from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from api.dependencies import get_repositories
from database import get_db
from infrastructure.repositories import Repositories
from models import Client
from schemas import AuthResponse, ClientLogin, ClientRegister
from security import create_access_token, hash_password, verify_password


router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=201)
def register(
    payload: ClientRegister,
    db: Session = Depends(get_db),
    repositories: Repositories = Depends(get_repositories),
):
    if repositories.clients.email_or_phone_exists(
        str(payload.email),
        payload.phone,
    ):
        raise HTTPException(
            status_code=409,
            detail="Клієнт з таким email або телефоном вже існує",
        )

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


@router.post("/login", response_model=AuthResponse)
def login(
    payload: ClientLogin,
    repositories: Repositories = Depends(get_repositories),
):
    client = repositories.clients.get_by_email(str(payload.email))
    if not client or not verify_password(payload.password, client.password):
        raise HTTPException(
            status_code=401,
            detail="Невірний email або пароль",
        )
    return {
        "message": "Вхід успішний",
        "client": client,
        "access_token": create_access_token(client.id),
    }
