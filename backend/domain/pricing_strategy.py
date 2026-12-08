from abc import ABC, abstractmethod
from datetime import date
from models import Car

class IPricingStrategy(ABC):
    @abstractmethod
    def calculate_base_cost(self, car: Car, days: int) -> float:
        pass

class StandardPricingStrategy(IPricingStrategy):
    def calculate_base_cost(self, car: Car, days: int) -> float:
        return round(car.daily_rate * days, 2)

class VehicleAgeAndTermPricingStrategy(IPricingStrategy):
    """
    Комбінована стратегія згідно ТЗ:
    - Коефіцієнт року випуску: новіші авто (<= 2 років) +15%, старші (> 7 років) -15%.
    - Знижка за термін: від 7 днів -10%, від 14 днів -20%.
    """
    def calculate_base_cost(self, car: Car, days: int) -> float:
        current_year = date.today().year
        age = current_year - car.release_year

        age_multiplier = 1.0
        if age <= 2:
            age_multiplier = 1.15
        elif age > 7:
            age_multiplier = 0.85

        term_discount = 1.0
        if days >= 14:
            term_discount = 0.80
        elif days >= 7:
            term_discount = 0.90

        raw_cost = car.daily_rate * days * age_multiplier * term_discount
        return round(raw_cost, 2)