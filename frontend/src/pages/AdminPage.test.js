import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { api } from "../api/client";
import AdminPage from "./AdminPage";

jest.mock("../api/client", () => ({
  api: {
    getCars: jest.fn(),
    getRentals: jest.fn(),
    updateCar: jest.fn(),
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
  api.updateCar.mockReset();
  api.issueRental.mockReset();
  api.returnRental.mockReset();
  api.getCars.mockResolvedValue([]);
  api.getRentals.mockResolvedValue([]);
  api.updateCar.mockResolvedValue({});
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

test("edits all car fields through the existing update endpoint", async () => {
  const car = {
    id: 8,
    brand: "Toyota",
    model: "Camry",
    car_type: "Sedan",
    release_year: 2020,
    market_value: 25000,
    daily_rate: 100,
    deposit_amount: 500,
    status: "available",
  };
  api.getCars.mockResolvedValue([car]);
  render(<AdminPage />);

  fireEvent.click(await screen.findByRole("button", { name: "Редагувати" }));
  const editForm = screen.getByRole("button", { name: "Зберегти зміни" }).closest("form");
  fireEvent.change(within(editForm).getByLabelText("Марка"), {
    target: { value: "Honda" },
  });
  fireEvent.change(within(editForm).getByLabelText("Модель"), {
    target: { value: "Accord" },
  });
  fireEvent.change(within(editForm).getByLabelText("Тип кузова"), {
    target: { value: "Van" },
  });
  fireEvent.change(within(editForm).getByLabelText("Рік випуску"), {
    target: { value: "2024" },
  });
  fireEvent.change(within(editForm).getByLabelText("Власна вартість"), {
    target: { value: "30000" },
  });
  fireEvent.change(within(editForm).getByLabelText("Ціна за добу"), {
    target: { value: "150" },
  });
  fireEvent.change(within(editForm).getByLabelText("Сума застави"), {
    target: { value: "750" },
  });
  fireEvent.change(within(editForm).getByLabelText("Статус"), {
    target: { value: "maintenance" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Зберегти зміни" }));

  await waitFor(() => {
    expect(api.updateCar).toHaveBeenCalledWith(8, {
      brand: "Honda",
      model: "Accord",
      car_type: "Van",
      release_year: 2024,
      market_value: 30000,
      daily_rate: 150,
      deposit_amount: 750,
      status: "maintenance",
    });
  });
});
