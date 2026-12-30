from datetime import date, timedelta

from application.exceptions import ValidationError
from models import Rental
from infrastructure.repositories import Repositories
from schemas import (
    FinancialCarReport,
    OccupancyItem,
    OccupancySummary,
)
from domain.money import money
from domain.enums import CarStatus, RentalStatus


class ReportService:
    def __init__(self, repositories: Repositories):
        self.repositories = repositories

    @staticmethod
    def _rental_days_in_period(
        rentals: list[Rental],
        period_start: date,
        period_end: date,
        today: date,
    ) -> int:
        period_end_exclusive = period_end + timedelta(days=1)
        occupied_intervals = []

        for rental in rentals:
            rental_end = rental.actual_return_date or rental.expected_return_date
            if rental.status == RentalStatus.ACTIVE.value and rental.actual_return_date is None:
                rental_end = max(rental_end, today + timedelta(days=1))

            interval_start = max(rental.issue_date, period_start)
            interval_end = min(rental_end, period_end_exclusive)
            if interval_start < interval_end:
                occupied_intervals.append((interval_start, interval_end))

        occupied_intervals.sort()
        occupied_days = 0
        merged_start = None
        merged_end = None
        for interval_start, interval_end in occupied_intervals:
            if merged_end is None:
                merged_start, merged_end = interval_start, interval_end
            elif interval_start <= merged_end:
                merged_end = max(merged_end, interval_end)
            else:
                occupied_days += (merged_end - merged_start).days
                merged_start, merged_end = interval_start, interval_end

        if merged_start is not None and merged_end is not None:
            occupied_days += (merged_end - merged_start).days
        return occupied_days

    def occupancy_report(self, start_date=None, end_date=None):
        today = date.today()
        if start_date is None and end_date is None:
            start_date = today.replace(day=1)
            end_date = today
        elif start_date is None or end_date is None:
            raise ValidationError(
                "Потрібно вказати і початкову, і кінцеву дату звіту"
            )
        if end_date < start_date:
            raise ValidationError(
                "Кінцева дата звіту не може бути раніше початкової"
            )

        period_days = (end_date - start_date).days + 1
        cars = self.repositories.cars.list_all(include_rentals=True)
        items = []
        summary = {
            "total_cars": len(cars),
            CarStatus.AVAILABLE.value: 0,
            CarStatus.RENTED.value: 0,
            CarStatus.MAINTENANCE.value: 0,
        }

        for car in cars:
            if car.status in summary:
                summary[car.status] += 1

            rental_count = len(car.rentals)
            active_rental_count = sum(
                1
                for rental in car.rentals
                if rental.status in RentalStatus.values()
                and rental.status in {
                    RentalStatus.PENDING.value,
                    RentalStatus.ACTIVE.value,
                }
            )
            active_returns = [
                rental.expected_return_date
                for rental in car.rentals
                if rental.status in {
                    RentalStatus.PENDING.value,
                    RentalStatus.ACTIVE.value,
                }
            ]
            period_rented_days = self._rental_days_in_period(
                car.rentals,
                start_date,
                end_date,
                today,
            )
            items.append(
                OccupancyItem(
                    car_id=car.id,
                    brand=car.brand,
                    model=car.model,
                    status=car.status,
                    rental_count=rental_count,
                    active_rental_count=active_rental_count,
                    period_rented_days=period_rented_days,
                    expected_free_date=(
                        max(active_returns) if active_returns else None
                    ),
                )
            )

        occupied_car_days = sum(item.period_rented_days for item in items)
        fleet_capacity_car_days = len(cars) * period_days
        utilization_percent = round(
            occupied_car_days / fleet_capacity_car_days * 100
            if fleet_capacity_car_days
            else 0,
            2,
        )
        summary.update(
            {
                "period_start": start_date,
                "period_end": end_date,
                "period_days": period_days,
                "occupied_car_days": occupied_car_days,
                "fleet_capacity_car_days": fleet_capacity_car_days,
                "utilization_percent": utilization_percent,
            }
        )
        return {
            "summary": OccupancySummary(**summary),
            "cars": items,
        }

    def financial_report(self):
        cars = self.repositories.cars.list_all(include_rentals=True)
        reports = []
        rental_revenue_total = money(0)
        fine_revenue_total = money(0)
        active_deposits_total = money(0)

        for car in cars:
            rental_revenue = money(
                sum(
                    rental.base_cost
                    for rental in car.rentals
                    if rental.status in {
                        RentalStatus.COMPLETED.value,
                        RentalStatus.FINED.value,
                    }
                ) or money(0)
            )
            fine_revenue = money(
                sum(
                    rental.fine_amount for rental in car.rentals
                ) or money(0)
            )
            active_deposits = money(
                sum(
                    rental.deposit_paid
                    for rental in car.rentals
                    if rental.status in {
                        RentalStatus.PENDING.value,
                        RentalStatus.ACTIVE.value,
                    }
                    and not rental.deposit_returned
                ) or money(0)
            )
            profit = money(
                rental_revenue + fine_revenue - car.market_value
            )
            payback = money(
                (
                    (rental_revenue + fine_revenue)
                    / car.market_value
                    * 100
                )
                if car.market_value
                else 0
            )
            reports.append(
                FinancialCarReport(
                    car_id=car.id,
                    brand=car.brand,
                    model=car.model,
                    rental_revenue=rental_revenue,
                    fine_revenue=fine_revenue,
                    active_deposits=active_deposits,
                    market_value=car.market_value,
                    profit=profit,
                    payback_percent=payback,
                )
            )
            rental_revenue_total += rental_revenue
            fine_revenue_total += fine_revenue
            active_deposits_total += active_deposits

        return {
            "cars": reports,
            "rental_revenue_total": money(rental_revenue_total),
            "fine_revenue_total": money(fine_revenue_total),
            "active_deposits_total": money(active_deposits_total),
        }
