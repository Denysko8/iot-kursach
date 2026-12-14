import { render, screen } from "@testing-library/react";
import { api } from "../api/client";
import ReportsPage from "./ReportsPage";

jest.mock("../api/client", () => ({
  api: {
    getOccupancyReport: jest.fn(),
    getFinancialReport: jest.fn(),
  },
}));

beforeEach(() => {
  api.getOccupancyReport.mockReset();
  api.getFinancialReport.mockReset();
});

test("renders occupancy and financial report totals", async () => {
  api.getOccupancyReport.mockResolvedValue({
    summary: {
      total_cars: 2,
      available: 1,
      rented: 1,
      maintenance: 0,
    },
    cars: [
      {
        car_id: 1,
        brand: "Toyota",
        model: "Camry",
        status: "rented",
        rental_count: 2,
        active_rental_count: 1,
        rented_days: 18,
        expected_free_date: "2030-07-12",
      },
    ],
  });
  api.getFinancialReport.mockResolvedValue({
    cars: [
      {
        car_id: 1,
        brand: "Toyota",
        model: "Camry",
        rental_revenue: 12500,
        fine_revenue: 500,
        active_deposits: 3000,
        market_value: 50000,
        profit: -37000,
        payback_percent: 26,
      },
    ],
    rental_revenue_total: 12500,
    fine_revenue_total: 500,
    active_deposits_total: 3000,
  });

  render(<ReportsPage />);

  expect(await screen.findByText("Завантаженість")).toBeInTheDocument();
  expect(screen.getByText("50%")).toBeInTheDocument();
  expect(screen.getByText("2030-07-12")).toBeInTheDocument();
  expect(screen.getByText("Загальний дохід")).toBeInTheDocument();
  expect(screen.getByText("26%")).toBeInTheDocument();
  expect(api.getOccupancyReport).toHaveBeenCalledTimes(1);
  expect(api.getFinancialReport).toHaveBeenCalledTimes(1);
});
