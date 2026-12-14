import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { api } from "../api/client";
import { AuthProvider } from "../context/AuthContext";
import AuthPage from "./AuthPage";

jest.mock("../api/client", () => ({
  api: {
    login: jest.fn(),
    register: jest.fn(),
  },
}));

const authResponse = {
  access_token: "test-access-token",
  token_type: "bearer",
  client: {
    id: 7,
    full_name: "Тестовий Клієнт",
    email: "client@example.com",
    is_admin: false,
  },
};

beforeEach(() => {
  localStorage.clear();
  api.login.mockReset();
  api.register.mockReset();
});

function renderAuthPage(setPage = jest.fn()) {
  render(
    <AuthProvider>
      <AuthPage setPage={setPage} />
    </AuthProvider>
  );
  return setPage;
}

test("logs in and persists the returned token and user", async () => {
  api.login.mockResolvedValue(authResponse);
  const setPage = renderAuthPage();

  fireEvent.change(screen.getByLabelText("Email"), {
    target: { value: "client@example.com" },
  });
  fireEvent.change(screen.getByLabelText("Пароль"), {
    target: { value: "password123" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Увійти" }));

  await waitFor(() => {
    expect(api.login).toHaveBeenCalledWith("client@example.com", "password123");
    expect(setPage).toHaveBeenCalledWith("catalog");
  });
  expect(JSON.parse(localStorage.getItem("car_rental_session"))).toEqual({
    user: authResponse.client,
    access_token: authResponse.access_token,
  });
});

test("registers a client and continues to the catalog", async () => {
  api.register.mockResolvedValue(authResponse);
  const setPage = renderAuthPage();
  fireEvent.click(screen.getByRole("button", { name: "Реєстрація" }));

  fireEvent.change(screen.getByLabelText("ПІБ"), {
    target: { value: "Тестовий Клієнт" },
  });
  fireEvent.change(screen.getByLabelText("Адреса"), {
    target: { value: "Київ, Тестова 1" },
  });
  fireEvent.change(screen.getByLabelText("Телефон"), {
    target: { value: "+380501234567" },
  });
  fireEvent.change(screen.getByLabelText("Email"), {
    target: { value: "client@example.com" },
  });
  fireEvent.change(screen.getByLabelText("Пароль"), {
    target: { value: "password123" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Зареєструватися" }));

  await waitFor(() => {
    expect(api.register).toHaveBeenCalledWith({
      full_name: "Тестовий Клієнт",
      address: "Київ, Тестова 1",
      phone: "+380501234567",
      email: "client@example.com",
      password: "password123",
    });
    expect(setPage).toHaveBeenCalledWith("catalog");
  });
});
