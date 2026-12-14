import { useEffect, useMemo, useState } from "react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

const todayISO = () => new Date().toISOString().slice(0, 10);

export default function CatalogPage({ setPage }) {
  const { user } = useAuth();
  const [cars, setCars] = useState([]);
  const [type, setType] = useState("all");
  const [availableOnly, setAvailableOnly] = useState(true);
  const [selectedCar, setSelectedCar] = useState(null);
  const [issueDate, setIssueDate] = useState(todayISO());
  const [returnDate, setReturnDate] = useState("");
  const [calculation, setCalculation] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.getCars().then(setCars).catch((err) => setError(err.message));
  }, []);

  const filteredCars = useMemo(
    () => cars.filter((car) =>
      (type === "all" || car.car_type === type) &&
      (!availableOnly || car.status === "available")),
    [cars, type, availableOnly]
  );

  const openBooking = (car) => {
    setSelectedCar(car);
    setIssueDate(todayISO());
    setReturnDate("");
    setCalculation(null);
    setError("");
  };

  const calculate = async () => {
    if (!issueDate || !returnDate) {
      setError("Оберіть дату видачі та очікувану дату повернення");
      return null;
    }
    const days = Math.ceil((new Date(`${returnDate}T00:00:00`) - new Date(`${issueDate}T00:00:00`)) / 86400000);
    if (days < 1) {
      setError("Дата повернення має бути пізніше дати видачі");
      setCalculation(null);
      return null;
    }
    setError("");
    setLoading(true);
    try {
      const data = await api.calculateCost(selectedCar.id, days);
      const result = { ...data, days };
      setCalculation(result);
      return result;
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setLoading(false);
    }
  };

  const createRental = async () => {
    if (!calculation) {
      await calculate();
      return;
    }
    setLoading(true);
    setError("");
    try {
      await api.createRental({
        client_id: user.id,
        car_id: selectedCar.id,
        issue_date: issueDate,
        expected_return_date: returnDate,
      });
      setSelectedCar(null);
      setPage("rentals");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="page">
      <div className="page-heading"><div><p className="eyebrow">Клієнтський каталог</p><h1>Оберіть автомобіль</h1></div></div>
      {error && <div className="alert error">{error}</div>}
      <div className="filter-bar card">
        <label>Тип кузова
          <select value={type} onChange={(e) => setType(e.target.value)}>
            <option value="all">Усі типи</option>
            <option value="Sedan">Sedan</option>
            <option value="SUV">SUV</option>
            <option value="Hatchback">Hatchback</option>
          </select>
        </label>
        <label className="checkbox-label">
          <input type="checkbox" checked={availableOnly} onChange={(e) => setAvailableOnly(e.target.checked)} />
          Показувати лише доступні
        </label>
      </div>
      <div className="car-grid">
        {filteredCars.map((car) => (
          <article className="car-card card" key={car.id}>
            <div className="car-card-top"><span className={`status ${car.status}`}>{car.status}</span><span className="year">{car.release_year}</span></div>
            <h2>{car.brand} {car.model}</h2>
            <p className="muted">{car.car_type}</p>
            <div className="car-specs">
              <div><span>За добу</span><strong>{car.daily_rate.toLocaleString("uk-UA")} грн</strong></div>
              <div><span>Застава</span><strong>{car.deposit_amount.toLocaleString("uk-UA")} грн</strong></div>
            </div>
            <button className="button primary" disabled={car.status !== "available"} onClick={() => openBooking(car)}>
              {car.status === "available" ? "Оформити заявку" : "Недоступне"}
            </button>
          </article>
        ))}
      </div>

      {selectedCar && (
        <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && setSelectedCar(null)}>
          <div className="modal card">
            <div className="modal-header">
              <h2>Бронювання: {selectedCar.brand} {selectedCar.model}</h2>
              <button className="icon-button" onClick={() => setSelectedCar(null)} aria-label="Закрити">×</button>
            </div>
            {error && <div className="alert error">{error}</div>}
            <div className="form-grid">
              <label>Дата видачі<input type="date" value={issueDate} onChange={(e) => { setIssueDate(e.target.value); setCalculation(null); }} /></label>
              <label>Дата повернення<input type="date" value={returnDate} onChange={(e) => { setReturnDate(e.target.value); setCalculation(null); }} /></label>
            </div>
            <button className="button secondary" onClick={calculate} disabled={loading}>Розрахувати вартість</button>
            {calculation && (
              <div className="calculation">
                <div><span>Термін оренди</span><strong>{calculation.days} діб</strong></div>
                <div><span>Базова вартість</span><strong>{calculation.base_cost.toLocaleString("uk-UA")} грн</strong></div>
                <div><span>Сума застави</span><strong>{calculation.deposit_amount.toLocaleString("uk-UA")} грн</strong></div>
                <p className="muted">Ураховано вік автомобіля та знижку за тривалість.</p>
              </div>
            )}
            <div className="modal-actions">
              <button className="button ghost" onClick={() => setSelectedCar(null)}>Скасувати</button>
              <button className="button primary" onClick={createRental} disabled={loading}>Підтвердити заявку</button>
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
