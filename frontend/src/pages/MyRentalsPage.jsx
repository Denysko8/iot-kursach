import { useEffect, useState } from "react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function MyRentalsPage() {
  const { user } = useAuth();
  const [rentals, setRentals] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getRentals(`?client_id=${user.id}`).then(setRentals).catch((err) => setError(err.message));
  }, [user.id]);

  return (
    <main className="page">
      <div className="page-heading"><div><p className="eyebrow">Особистий кабінет</p><h1>Мої угоди</h1></div></div>
      {error && <div className="alert error">{error}</div>}
      <div className="table-wrap card">
        <table>
          <thead><tr><th>Авто</th><th>Видача</th><th>Очікуване повернення</th><th>Факт. повернення</th><th>Застава</th><th>Повернення застави</th><th>База</th><th>Штраф</th><th>Разом</th><th>Статус</th></tr></thead>
          <tbody>
            {rentals.map((rental) => (
              <tr key={rental.id}>
                <td>{rental.car ? `${rental.car.brand} ${rental.car.model}` : `Авто №${rental.car_id}`}</td>
                <td>{rental.issue_date}</td><td>{rental.expected_return_date}</td>
                <td>{rental.actual_return_date || "—"}</td>
                <td>{rental.deposit_paid.toLocaleString("uk-UA")} грн</td>
                <td>{rental.deposit_returned ? "Повернено" : "На утриманні"}</td>
                <td>{rental.base_cost.toLocaleString("uk-UA")} грн</td>
                <td>{rental.fine_amount.toLocaleString("uk-UA")} грн</td>
                <td><strong>{rental.total_cost.toLocaleString("uk-UA")} грн</strong></td>
                <td><span className={`status ${rental.status}`}>{rental.status}</span></td>
              </tr>
            ))}
            {!rentals.length && <tr><td colSpan="10" className="empty">У вас ще немає угод</td></tr>}
          </tbody>
        </table>
      </div>
    </main>
  );
}
