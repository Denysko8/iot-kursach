import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { api } from "../api/client";
import AdminPage from "./AdminPage";

jest.mock("../api/client", () => ({
  api: {
    getCars: jest.fn(),
    getRentals: jest.fn(),
    issueRental: jest.fn(),
    returnRental: jest.fn(),
  },
}));

const pendingRental = {
  id: 21,
  client_id: 5,
  car_id: 3,
  issue_date: "2030-06-01",
  expected_return_date: "2030-06-04",
  actual_return_date: null,
  deposit_paid: 0,
  deposit_returned: false,
  base_cost: 3600,
  fine_amount: 0,
  total_cost: 3600,
  status: "pending",
  client: { full_name: "Тестовий клієнт" },
  car: { brand: "Skoda", model: "Octavia" },
};

const activeRental = {
  ...pendingRental,
  status: "active",
  deposit_paid: 3000,
};

beforeEach(() => {
  api.getCars.mockReset();
  api.getRentals.mockReset();
  api.issueRental.mockReset();
  api.returnRental.mockReset();
  api.getCars.mockResolvedValue([]);
  api.issueRental.mockResolvedValue({});
  api.returnRental.mockResolvedValue({});
});

test("issues a pending rental, then submits the vehicle return form", async () => {
  api.getRentals
    .mockResolvedValueOnce([pendingRental])
    .mockResolvedValue([activeRental]);
  render(<AdminPage />);

  fireEvent.click(screen.getByRole("button", { name: "Управління угодами" }));
  fireEvent.click(
    await screen.findByRole("button", {
      name: "Видати авто та прийняти заставу",
    })
  );
  await waitFor(() => {
    expect(api.issueRental).toHaveBeenCalledWith(pendingRental.id);
  });

  fireEvent.click(await screen.findByRole("button", { name: "Прийняти авто" }));
  fireEvent.change(screen.getByLabelText("Фактична дата повернення"), {
    target: { value: "2030-06-05" },
  });
  fireEvent.click(
    screen.getByLabelText("Авто повернуто в неналежному вигляді")
  );
  fireEvent.change(screen.getByLabelText("Сума штрафу"), {
    target: { value: "750" },
  });
  fireEvent.click(
    screen.getAllByRole("button", { name: "Прийняти авто" })[1]
  );

  await waitFor(() => {
    expect(api.returnRental).toHaveBeenCalledWith(pendingRental.id, {
      actual_return_date: "2030-06-05",
      is_damaged: true,
      damage_fee: 750,
    });
  });
  expect(await screen.findByText("Автомобіль прийнято")).toBeInTheDocument();
});
