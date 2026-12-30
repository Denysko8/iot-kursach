import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { api } from "../api/client";
import CatalogPage from "./CatalogPage";

jest.mock("../api/client", () => ({
  api: {
    getCars: jest.fn(),
    calculateCost: jest.fn(),
    createRental: jest.fn(),
  },
}));

const availableCar = {
  id: 11,
  brand: "Honda",
  model: "Civic",
  car_type: "Sedan",
  release_year: 2022,
  market_value: 800000,
  daily_rate: 1200,
  deposit_amount: 5000,
  status: "available",
};

const rentedCar = {
  ...availableCar,
  id: 12,
  brand: "BMW",
  model: "X5",
  car_type: "SUV",
  status: "rented",
};

const vanCar = {
  ...availableCar,
  id: 13,
  brand: "Ford",
  model: "Transit",
  car_type: "Van",
};

beforeEach(() => {
  api.getCars.mockReset();
  api.calculateCost.mockReset();
  api.createRental.mockReset();
});

test("filters the catalog by availability and body type", async () => {
  api.getCars.mockResolvedValue([availableCar, rentedCar, vanCar]);
  render(<CatalogPage setPage={jest.fn()} />);

  expect(await screen.findByText("Honda Civic")).toBeInTheDocument();
  expect(screen.queryByText("BMW X5")).not.toBeInTheDocument();

  fireEvent.click(screen.getByLabelText("Показувати лише доступні"));
  expect(screen.getByText("BMW X5")).toBeInTheDocument();

  fireEvent.change(screen.getByLabelText("Тип кузова"), {
    target: { value: "Van" },
  });
  expect(screen.getByText("Ford Transit")).toBeInTheDocument();
  expect(screen.queryByText("Honda Civic")).not.toBeInTheDocument();

  fireEvent.change(screen.getByLabelText("Тип кузова"), {
    target: { value: "SUV" },
  });
  expect(screen.getByText("BMW X5")).toBeInTheDocument();
  expect(screen.queryByText("Honda Civic")).not.toBeInTheDocument();
});

test("calculates a booking and submits the matching rental dates", async () => {
  api.getCars.mockResolvedValue([availableCar]);
  api.calculateCost.mockResolvedValue({
    car_id: availableCar.id,
    days: 2,
    base_cost: 2400,
    deposit_amount: availableCar.deposit_amount,
    daily_rate: availableCar.daily_rate,
  });
  api.createRental.mockResolvedValue({ id: 51 });
  const setPage = jest.fn();
  render(<CatalogPage setPage={setPage} />);

  fireEvent.click(await screen.findByRole("button", { name: "Оформити заявку" }));
  fireEvent.change(screen.getByLabelText("Дата видачі"), {
    target: { value: "2030-01-10" },
  });
  fireEvent.change(screen.getByLabelText("Дата повернення"), {
    target: { value: "2030-01-12" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Розрахувати вартість" }));

  expect(await screen.findByText("2 діб")).toBeInTheDocument();
  expect(screen.getByText(/2[\s\u00a0\u202f]400 грн/)).toBeInTheDocument();
  expect(screen.getAllByText(/5[\s\u00a0\u202f]000 грн/)).toHaveLength(2);
  expect(api.calculateCost).toHaveBeenCalledWith(availableCar.id, 2);

  fireEvent.click(screen.getByRole("button", { name: "Підтвердити заявку" }));
  await waitFor(() => {
    expect(api.createRental).toHaveBeenCalledWith({
      car_id: availableCar.id,
      issue_date: "2030-01-10",
      expected_return_date: "2030-01-12",
    });
    expect(setPage).toHaveBeenCalledWith("rentals");
  });
});
