import { useEffect, useState } from "react";
import { api } from "../api/client";

const money = (value) => Number(value || 0).toLocaleString("uk-UA", { maximumFractionDigits: 2 });

function formatDateInput(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function getDefaultPeriod() {
  const today = new Date();
  return {
    startDate: formatDateInput(new Date(today.getFullYear(), today.getMonth(), 1)),
    endDate: formatDateInput(today),
  };
}

export default function ReportsPage() {
  const [occupancy, setOccupancy] = useState(null);
  const [financial, setFinancial] = useState(null);
  const [error, setError] = useState("");
  const [selectedPeriod, setSelectedPeriod] = useState(getDefaultPeriod);
  const [appliedPeriod, setAppliedPeriod] = useState(getDefaultPeriod);

  useEffect(() => {
    Promise.all([
      api.getOccupancyReport(appliedPeriod.startDate, appliedPeriod.endDate),
      api.getFinancialReport(),
    ])
      .then(([occupancyData, financialData]) => {
        setOccupancy(occupancyData);
        setFinancial(financialData);
      })
      .catch((err) => setError(err.message));
  }, [appliedPeriod]);

  const applyPeriod = (event) => {
    event.preventDefault();
    if (selectedPeriod.endDate < selectedPeriod.startDate) {
      setError("Кінцева дата не може бути раніше початкової");
      return;
    }
    setError("");
    setAppliedPeriod(selectedPeriod);
  };

  const utilization = occupancy?.summary?.utilization_percent || 0;
  const totalIncome = financial
    ? (financial.rental_revenue_total || 0) + (financial.fine_revenue_total || 0)
    : 0;

  return (
    <main className="page">
      <div className="page-heading"><div><p className="eyebrow">Аналітика</p><h1>Фінансові та операційні звіти</h1></div></div>
      {error && <div className="alert error">{error}</div>}

      <section>
        <h2>Звіт 1: зайнятість автопарку</h2>
        <form className="filter-bar card report-period" onSubmit={applyPeriod}>
          <label>Початок періоду
            <input
              type="date"
              required
              value={selectedPeriod.startDate}
              onChange={(event) => setSelectedPeriod({
                ...selectedPeriod,
                startDate: event.target.value,
              })}
            />
          </label>
          <label>Кінець періоду
            <input
              type="date"
              required
              value={selectedPeriod.endDate}
              onChange={(event) => setSelectedPeriod({
                ...selectedPeriod,
                endDate: event.target.value,
              })}
            />
          </label>
          <button className="button secondary">Оновити звіт</button>
        </form>
        {occupancy && (
          <>
            <p className="muted">
              Період: {occupancy.summary.period_start} — {occupancy.summary.period_end}.
              Завантаженість = зайняті авто-дні / загальна місткість автопарку в авто-днях.
            </p>
            <div className="kpi-grid">
              <article className="kpi card"><span>Всього авто</span><strong>{occupancy.summary.total_cars}</strong></article>
              <article className="kpi card"><span>Вільні</span><strong>{occupancy.summary.available}</strong></article>
              <article className="kpi card"><span>В прокаті</span><strong>{occupancy.summary.rented}</strong></article>
              <article className="kpi card"><span>На обслуговуванні</span><strong>{occupancy.summary.maintenance}</strong></article>
              <article className="kpi card accent"><span>Завантаженість за період</span><strong>{utilization}%</strong></article>
            </div>
            <div className="table-wrap card">
              <table>
                <thead><tr><th>Автомобіль</th><th>Статус</th><th>Кількість угод</th><th>Активні угоди</th><th>Днів у періоді</th><th>Очікуване звільнення</th></tr></thead>
                <tbody>
                  {occupancy.cars.map((car) => (
                    <tr key={car.car_id}>
                      <td>{car.brand} {car.model}</td>
                      <td><span className={`status ${car.status}`}>{car.status}</span></td>
                      <td>{car.rental_count}</td><td>{car.active_rental_count}</td>
                      <td>{car.period_rented_days}</td><td>{car.expected_free_date || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>

      <section>
        <h2>Звіт 2: фінансові показники</h2>
        {financial && (
          <>
            <div className="kpi-grid">
              <article className="kpi card"><span>Виторг від оренди</span><strong>{money(financial.rental_revenue_total)} грн</strong></article>
              <article className="kpi card"><span>Отримані штрафи</span><strong>{money(financial.fine_revenue_total)} грн</strong></article>
              <article className="kpi card"><span>Активні застави</span><strong>{money(financial.active_deposits_total)} грн</strong></article>
              <article className="kpi card accent"><span>Загальний дохід</span><strong>{money(totalIncome)} грн</strong></article>
            </div>
            <div className="table-wrap card">
              <table>
                <thead><tr><th>Автомобіль</th><th>Виторг</th><th>Штрафи</th><th>Активні застави</th><th>Власна вартість</th><th>Прибутковість</th><th>Окупність</th></tr></thead>
                <tbody>
                  {financial.cars.map((car) => (
                    <tr key={car.car_id}>
                      <td>{car.brand} {car.model}</td>
                      <td>{money(car.rental_revenue)} грн</td>
                      <td>{money(car.fine_revenue)} грн</td>
                      <td>{money(car.active_deposits)} грн</td>
                      <td>{money(car.market_value)} грн</td>
                      <td>{money(car.profit)} грн</td>
                      <td><strong>{money(car.payback_percent)}%</strong></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>
    </main>
  );
}
