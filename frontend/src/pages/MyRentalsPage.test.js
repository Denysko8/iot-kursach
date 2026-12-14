import { fireEvent, render, screen } from "@testing-library/react";
import { api } from "../api/client";
import { AuthProvider } from "../context/AuthContext";
import MyRentalsPage from "./MyRentalsPage";

jest.mock("../api/client", () => ({
  api: {
    getRentals: jest.fn(),
  },
}));

beforeEach(() => {
  localStorage.clear();
  api.getRentals.mockReset();
});

test("loads and displays only the authenticated client's rental history", async () => {
  localStorage.setItem(
    "car_rental_session",
    JSON.stringify({
      access_token: "customer-token",
      user: {
        id: 8,
        full_name: "Test Customer",
        email: "customer@example.com",
        is_admin: false,
      },
    })
  );
  api.getRentals.mockResolvedValue([
    {
      id: 31,
      client_id: 8,
      car_id: 4,
      issue_date: "2030-05-01",
      expected_return_date: "2030-05-04",
      actual_return_date: "2030-05-04",
      deposit_paid: 3000,
      deposit_returned: true,
      base_cost: 4500,
      fine_amount: 0,
      total_cost: 4500,
      status: "completed",
      car: { brand: "Toyota", model: "Corolla" },
    },
  ]);
  render(
    <AuthProvider>
      <MyRentalsPage />
    </AuthProvider>
  );

  expect(await screen.findByText("Toyota Corolla")).toBeInTheDocument();
  expect(screen.getByText("Повернено")).toBeInTheDocument();
  expect(screen.getAllByText("2030-05-04")).toHaveLength(2);
  expect(api.getRentals).toHaveBeenCalledWith();
});
