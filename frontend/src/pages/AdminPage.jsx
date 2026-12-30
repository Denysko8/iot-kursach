import { useEffect, useState } from "react";
import { api } from "../api/client";

const emptyCar = {
  brand: "",
  model: "",
  car_type: "Sedan",
  release_year: new Date().getFullYear(),
  market_value: "",
  daily_rate: "",
  deposit_amount: "",
};

export default function AdminPage() {
  const [tab, setTab] = useState("cars");
  const [cars, setCars] = useState([]);
  const [rentals, setRentals] = useState([]);
  const [clients, setClients] = useState([]);
  const [carForm, setCarForm] = useState(emptyCar);
  const [editingCar, setEditingCar] = useState(null);
  const [selectedClient, setSelectedClient] = useState(null);
  const [clientRentals, setClientRentals] = useState([]);
  const [returnRental, setReturnRental] = useState(null);
  const [returnForm, setReturnForm] = useState({
    actual_return_date: new Date().toISOString().slice(0, 10),
    is_damaged: false,
    damage_fee: 0,
  });
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const loadCars = () => api.getCars().then(setCars).catch((err) => setError(err.message));
  const loadRentals = () => api.getRentals().then(setRentals).catch((err) => setError(err.message));
  const loadClients = () => api.getClients().then(setClients).catch((err) => setError(err.message));

  useEffect(() => {
    loadCars();
    loadRentals();
  }, []);

  const saveCar = async (event) => {
    event.preventDefault();
    setError("");
    setMessage("");
    const payload = {
      ...carForm,
      release_year: Number(carForm.release_year),
      market_value: Number(carForm.market_value),
      daily_rate: Number(carForm.daily_rate),
      deposit_amount: Number(carForm.deposit_amount),
    };
    try {
      await api.createCar(payload);
      setCarForm(emptyCar);
      setMessage("Автомобіль додано");
      loadCars();
    } catch (err) {
      setError(err.message);
    }
  };

  const startEdit = (car) => {
    setEditingCar({ ...car });
  };

  const saveEdit = async (event) => {
    event.preventDefault();
    setError("");
    try {
      await api.updateCar(editingCar.id, {
        brand: editingCar.brand,
        model: editingCar.model,
        car_type: editingCar.car_type,
        release_year: Number(editingCar.release_year),
        market_value: Number(editingCar.market_value),
        daily_rate: Number(editingCar.daily_rate),
        deposit_amount: Number(editingCar.deposit_amount),
        status: editingCar.status,
      });
      setEditingCar(null);
      setMessage("Автомобіль оновлено");
      loadCars();
    } catch (err) {
      setError(err.message);
    }
  };

  const selectClient = async (client) => {
    setError("");
    setSelectedClient(client);
    setClientRentals([]);
    try {
      const data = await api.getRentals(`?client_id=${client.id}`);
      setClientRentals(data);
    } catch (err) {
      setError(err.message);
    }
  };

  const removeCar = async (id) => {
    if (!window.confirm("Видалити цей автомобіль?")) return;
    setError("");
    try {
      await api.deleteCar(id);
      setMessage("Автомобіль видалено");
      loadCars();
    } catch (err) {
      setError(err.message);
    }
  };

  const issueRental = async (id) => {
    setError("");
    try {
      await api.issueRental(id);
      setMessage("Застава прийнята, авто видано");
      loadCars();
      loadRentals();
    } catch (err) {
      setError(err.message);
    }
  };

  const acceptReturn = async (event) => {
    event.preventDefault();
    setError("");
    try {
      await api.returnRental(returnRental.id, {
        actual_return_date: returnForm.actual_return_date,
        is_damaged: returnForm.is_damaged,
        damage_fee: Number(returnForm.damage_fee),
      });
      setReturnRental(null);
      setMessage("Автомобіль прийнято");
      loadCars();
      loadRentals();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <main className="page">
      <div className="page-heading"><div><p className="eyebrow">Панель адміністратора</p><h1>Керування прокатом</h1></div></div>
      {error && <div className="alert error">{error}</div>}
      {message && <div className="alert success">{message}</div>}
      <div className="tabs card-tabs">
        <button className={tab === "cars" ? "active" : ""} onClick={() => setTab("cars")}>Управління автопарком</button>
        <button className={tab === "rentals" ? "active" : ""} onClick={() => setTab("rentals")}>Управління угодами</button>
        <button className={tab === "clients" ? "active" : ""} onClick={() => { setTab("clients"); loadClients(); }}>Клієнти</button>
      </div>

      {tab === "cars" && (
        <>
          <form className="car-form card" onSubmit={saveCar}>
            <h2>Додати автомобіль</h2>
            <div className="form-grid">
              <label>Марка<input required value={carForm.brand} onChange={(e) => setCarForm({ ...carForm, brand: e.target.value })} /></label>
              <label>Модель<input required value={carForm.model} onChange={(e) => setCarForm({ ...carForm, model: e.target.value })} /></label>
              <label>Тип кузова<select value={carForm.car_type} onChange={(e) => setCarForm({ ...carForm, car_type: e.target.value })}><option>Sedan</option><option>SUV</option><option>Hatchback</option><option>Van</option></select></label>
              <label>Рік випуску<input type="number" required min="1900" max="2100" value={carForm.release_year} onChange={(e) => setCarForm({ ...carForm, release_year: e.target.value })} /></label>
              <label>Власна вартість<input type="number" required min="1" value={carForm.market_value} onChange={(e) => setCarForm({ ...carForm, market_value: e.target.value })} /></label>
              <label>Ціна за добу<input type="number" required min="1" value={carForm.daily_rate} onChange={(e) => setCarForm({ ...carForm, daily_rate: e.target.value })} /></label>
              <label>Сума застави<input type="number" required min="1" value={carForm.deposit_amount} onChange={(e) => setCarForm({ ...carForm, deposit_amount: e.target.value })} /></label>
            </div>
            <button className="button primary">Додати авто</button>
          </form>

          <div className="table-wrap card">
            <table>
              <thead><tr><th>ID</th><th>Авто</th><th>Тип</th><th>Рік</th><th>Вартість оренди</th><th>Статус</th><th>Дії</th></tr></thead>
              <tbody>
                {cars.map((car) => (
                  <tr key={car.id}>
                    <td>{car.id}</td><td>{car.brand} {car.model}</td><td>{car.car_type}</td><td>{car.release_year}</td>
                    <td>{car.daily_rate.toLocaleString("uk-UA")} грн</td>
                    <td>{car.status}</td>
                    <td>
                      <button className="button small secondary" onClick={() => startEdit(car)}>Редагувати</button>
                      <button className="button small danger" onClick={() => removeCar(car.id)}>Видалити</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === "rentals" && (
        <div className="table-wrap card">
          <table>
            <thead><tr><th>ID</th><th>Клієнт</th><th>Авто</th><th>Дати</th><th>Застава</th><th>Статус</th><th>Дія</th></tr></thead>
            <tbody>
              {rentals.map((rental) => (
                <tr key={rental.id}>
                  <td>{rental.id}</td>
                  <td>{rental.client?.full_name || `Клієнт №${rental.client_id}`}</td>
                  <td>{rental.car ? `${rental.car.brand} ${rental.car.model}` : `Авто №${rental.car_id}`}</td>
                  <td>{rental.issue_date} — {rental.expected_return_date}</td>
                  <td>{rental.deposit_paid.toLocaleString("uk-UA")} грн</td>
                  <td><span className={`status ${rental.status}`}>{rental.status}</span></td>
                  <td>
                    {rental.status === "pending" && <button className="button small primary" onClick={() => issueRental(rental.id)}>Видати авто та прийняти заставу</button>}
                    {rental.status === "active" && <button className="button small secondary" onClick={() => setReturnRental(rental)}>Прийняти авто</button>}
                  </td>
                </tr>
              ))}
              {!rentals.length && <tr><td colSpan="7" className="empty">Угод ще немає</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {tab === "clients" && (
        <section>
          {selectedClient ? (
            <>
              <div className="page-heading">
                <div>
                  <h2>{selectedClient.full_name}</h2>
                  <p>{selectedClient.address} · {selectedClient.phone} · {selectedClient.email}</p>
                </div>
                <button className="button ghost" onClick={() => setSelectedClient(null)}>
                  До списку клієнтів
                </button>
              </div>
              <div className="table-wrap card">
                <table>
                  <thead><tr><th>ID</th><th>Автомобіль</th><th>Дати</th><th>Статус</th><th>Базова вартість</th><th>Штраф</th><th>Застава</th></tr></thead>
                  <tbody>
                    {clientRentals.map((rental) => (
                      <tr key={rental.id}>
                        <td>{rental.id}</td>
                        <td>{rental.car ? `${rental.car.brand} ${rental.car.model}` : `Авто №${rental.car_id}`}</td>
                        <td>{rental.issue_date} — {rental.expected_return_date}</td>
                        <td>{rental.status}</td>
                        <td>{rental.base_cost.toLocaleString("uk-UA")} грн</td>
                        <td>{rental.fine_amount.toLocaleString("uk-UA")} грн</td>
                        <td>{rental.deposit_paid.toLocaleString("uk-UA")} грн</td>
                      </tr>
                    ))}
                    {!clientRentals.length && <tr><td colSpan="7" className="empty">У клієнта ще немає угод</td></tr>}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <div className="table-wrap card">
              <table>
                <thead><tr><th>ПІБ</th><th>Адреса</th><th>Телефон</th><th>Email</th><th>Дії</th></tr></thead>
                <tbody>
                  {clients.map((client) => (
                    <tr key={client.id}>
                      <td>{client.full_name}</td>
                      <td>{client.address}</td>
                      <td>{client.phone}</td>
                      <td>{client.email}</td>
                      <td><button className="button small secondary" onClick={() => selectClient(client)}>Переглянути угоди</button></td>
                    </tr>
                  ))}
                  {!clients.length && <tr><td colSpan="5" className="empty">Клієнтів не знайдено</td></tr>}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {editingCar && (
        <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && setEditingCar(null)}>
          <form className="modal card" onSubmit={saveEdit}>
            <div className="modal-header">
              <h2>Редагування автомобіля</h2>
              <button type="button" className="icon-button" onClick={() => setEditingCar(null)} aria-label="Закрити">×</button>
            </div>
            <div className="form-grid">
              <label>Марка<input required value={editingCar.brand} onChange={(e) => setEditingCar({ ...editingCar, brand: e.target.value })} /></label>
              <label>Модель<input required value={editingCar.model} onChange={(e) => setEditingCar({ ...editingCar, model: e.target.value })} /></label>
              <label>Тип кузова<select value={editingCar.car_type} onChange={(e) => setEditingCar({ ...editingCar, car_type: e.target.value })}><option>Sedan</option><option>SUV</option><option>Hatchback</option><option>Van</option></select></label>
              <label>Рік випуску<input type="number" required min="1900" max="2100" value={editingCar.release_year} onChange={(e) => setEditingCar({ ...editingCar, release_year: e.target.value })} /></label>
              <label>Власна вартість<input type="number" required min="1" value={editingCar.market_value} onChange={(e) => setEditingCar({ ...editingCar, market_value: e.target.value })} /></label>
              <label>Ціна за добу<input type="number" required min="1" value={editingCar.daily_rate} onChange={(e) => setEditingCar({ ...editingCar, daily_rate: e.target.value })} /></label>
              <label>Сума застави<input type="number" required min="1" value={editingCar.deposit_amount} onChange={(e) => setEditingCar({ ...editingCar, deposit_amount: e.target.value })} /></label>
              <label>Статус<select value={editingCar.status} onChange={(e) => setEditingCar({ ...editingCar, status: e.target.value })}><option value="available">available</option><option value="rented">rented</option><option value="maintenance">maintenance</option></select></label>
            </div>
            <div className="modal-actions">
              <button type="button" className="button ghost" onClick={() => setEditingCar(null)}>Скасувати</button>
              <button className="button primary">Зберегти зміни</button>
            </div>
          </form>
        </div>
      )}

      {returnRental && (
        <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && setReturnRental(null)}>
          <form className="modal card" onSubmit={acceptReturn}>
            <div className="modal-header"><h2>Прийняття авто №{returnRental.id}</h2><button type="button" className="icon-button" onClick={() => setReturnRental(null)}>×</button></div>
            <label>Фактична дата повернення<input type="date" required value={returnForm.actual_return_date} onChange={(e) => setReturnForm({ ...returnForm, actual_return_date: e.target.value })} /></label>
            <label className="checkbox-label"><input type="checkbox" checked={returnForm.is_damaged} onChange={(e) => setReturnForm({ ...returnForm, is_damaged: e.target.checked })} />Авто повернуто в неналежному вигляді</label>
            <label>Сума штрафу<input type="number" min="0" value={returnForm.damage_fee} onChange={(e) => setReturnForm({ ...returnForm, damage_fee: e.target.value })} /></label>
            <div className="modal-actions"><button type="button" className="button ghost" onClick={() => setReturnRental(null)}>Скасувати</button><button className="button primary">Прийняти авто</button></div>
          </form>
        </div>
      )}
    </main>
  );
}
