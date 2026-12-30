from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query

from api.dependencies import (
    get_report_service,
    raise_application_error,
    require_admin,
)
from application.exceptions import ApplicationError
from application.report_service import ReportService
from models import Client
from schemas import FinancialReport, OccupancyReport


router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/occupancy", response_model=OccupancyReport)
def occupancy_report(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    service: ReportService = Depends(get_report_service),
    _admin: Client = Depends(require_admin),
):
    try:
        return service.occupancy_report(start_date, end_date)
    except ApplicationError as exc:
        raise raise_application_error(exc)


@router.get("/financial", response_model=FinancialReport)
def financial_report(
    service: ReportService = Depends(get_report_service),
    _admin: Client = Depends(require_admin),
):
    return service.financial_report()
