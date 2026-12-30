from fastapi import APIRouter, Depends

from api.dependencies import get_client_service, require_admin
from application.client_service import ClientService
from models import Client
from schemas import ClientSummary


router = APIRouter(prefix="/api/clients", tags=["clients"])


@router.get("", response_model=list[ClientSummary])
def list_clients(
    service: ClientService = Depends(get_client_service),
    _admin: Client = Depends(require_admin),
):
    return service.list_customers()
