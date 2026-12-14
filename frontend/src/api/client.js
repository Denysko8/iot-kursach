const API_URL = "http://localhost:8000/api";

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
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
    }),
  register: (payload) =>
    request("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getCars: (params = "") => request(`/cars${params}`),
  getCar: (id) => request(`/cars/${id}`),
  createCar: (payload) =>
    request("/cars", { method: "POST", body: JSON.stringify(payload) }),
  updateCar: (id, payload) =>
    request(`/cars/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteCar: (id) => request(`/cars/${id}`, { method: "DELETE" }),
  getRentals: (params = "") => request(`/rentals${params}`),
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
  getOccupancyReport: () => request("/reports/occupancy"),
  getFinancialReport: () => request("/reports/financial"),
};
