import { fireEvent, render, screen } from "@testing-library/react";
import { api } from "../api/client";
import AdminPage from "./AdminPage";

jest.mock("../api/client", () => ({
  api: {
    getCars: jest.fn(),
    getRentals: jest.fn(),
    getClients: jest.fn(),
    updateCar: jest.fn(),
    issueRental: jest.fn(),
    returnRental: jest.fn(),
  },
}));

beforeEach(() => {
  api.getCars.mockReset().mockResolvedValue([]);
  api.getRentals.mockReset().mockResolvedValue([
    {
      id: 21,
      car_id: 3,
      issue_date: "2030-06-01",
      expected_return_date: "2030-06-04",
      status: "completed",
      base_cost: 3600,
      fine_amount: 0,
      deposit_paid: 3000,
      car: { brand: "Skoda", model: "Octavia" },
    },
  ]);
  api.getClients.mockReset().mockResolvedValue([
    {
      id: 5,
      full_name: "Тестовий клієнт",
      address: "Тестова адреса",
      phone: "+380501234567",
      email: "customer@test.local",
    },
  ]);
});

test("shows client details and loads that client's rentals", async () => {
  render(<AdminPage />);

  fireEvent.click(screen.getByRole("button", { name: "Клієнти" }));
  expect(await screen.findByText("Тестовий клієнт")).toBeInTheDocument();
  expect(screen.getByText("Тестова адреса")).toBeInTheDocument();
  expect(screen.getByText("+380501234567")).toBeInTheDocument();
  expect(screen.getByText("customer@test.local")).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: "Переглянути угоди" }));
  expect(await screen.findByText("Skoda Octavia")).toBeInTheDocument();
  expect(api.getRentals).toHaveBeenLastCalledWith("?client_id=5");
});
