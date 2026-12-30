from application.exceptions import ConflictError, UnauthorizedError
from infrastructure.repositories import Repositories
from models import Client
from security import create_access_token, hash_password, verify_password


class AuthService:
    def __init__(self, db, repositories: Repositories):
        self.db = db
        self.repositories = repositories

    def register(self, payload):
        if self.repositories.clients.email_or_phone_exists(
            str(payload.email),
            payload.phone,
        ):
            raise ConflictError(
                "Клієнт з таким email або телефоном вже існує"
            )

        client = Client(
            full_name=payload.full_name,
            address=payload.address,
            phone=payload.phone,
            email=str(payload.email),
            password=hash_password(payload.password),
            is_admin=False,
        )
        self.repositories.clients.add(client)
        self.db.commit()
        self.db.refresh(client)
        return {
            "message": "Реєстрація успішна",
            "client": client,
            "access_token": create_access_token(client.id),
        }

    def login(self, payload):
        client = self.repositories.clients.get_by_email(str(payload.email))
        if not client or not verify_password(
            payload.password,
            client.password,
        ):
            raise UnauthorizedError("Невірний email або пароль")
        return {
            "message": "Вхід успішний",
            "client": client,
            "access_token": create_access_token(client.id),
        }
