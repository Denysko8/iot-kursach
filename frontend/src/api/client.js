const API_URL = "http://localhost:8000/api";
const SESSION_KEY = "car_rental_session";

async function request(path, options = {}) {
  const { skipAuth = false, ...fetchOptions } = options;
  const headers = {
    "Content-Type": "application/json",
    ...(fetchOptions.headers || {}),
  };

  if (!skipAuth) {
    try {
      const session = JSON.parse(localStorage.getItem(SESSION_KEY));
      if (session?.access_token) {
        headers.Authorization = `Bearer ${session.access_token}`;
      }
    } catch {
      localStorage.removeItem(SESSION_KEY);
    }
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...fetchOptions,
    headers,
  });

  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    if (Array.isArray(detail)) {
      throw new Error(detail.map((item) => item.msg).join("; "));
    }
    throw new Error(typeof detail === "string" ? detail : "Помилка запиту до сервера");
  }
  return data;
}

export const api = {
  login: (email, password) =>
    request("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
      skipAuth: true,
    }),
  register: (payload) =>
    request("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuth: true,
    }),
  getCars: (params = "") => request(`/cars${params}`),
  getCar: (id) => request(`/cars/${id}`),
  createCar: (payload) =>
    request("/cars", { method: "POST", body: JSON.stringify(payload) }),
  updateCar: (id, payload) =>
    request(`/cars/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteCar: (id) => request(`/cars/${id}`, { method: "DELETE" }),
  getRentals: (params = "") => request(`/rentals${params}`),
  getClients: () => request("/clients"),
  createRental: (payload) =>
    request("/rentals", { method: "POST", body: JSON.stringify(payload) }),
  issueRental: (id) =>
    request(`/rentals/${id}/issue`, { method: "POST" }),
  returnRental: (id, payload) =>
    request(`/rentals/${id}/return`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  calculateCost: (carId, days) =>
    request(`/cost/calculate?car_id=${carId}&days=${days}`, { method: "POST" }),
  getOccupancyReport: (startDate, endDate) =>
    request(
      `/reports/occupancy?start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}`
    ),
  getFinancialReport: () => request("/reports/financial"),
};
