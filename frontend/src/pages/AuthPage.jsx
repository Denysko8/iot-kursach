import { useState } from "react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function AuthPage({ setPage }) {
  const { setUser } = useAuth();
  const [mode, setMode] = useState("login");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [login, setLogin] = useState({ email: "", password: "" });
  const [register, setRegister] = useState({
    full_name: "",
    address: "",
    phone: "",
    email: "",
    password: "",
  });

  const submitLogin = async (event) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const response = await api.login(login.email, login.password);
      setUser(response.client);
      setPage(response.client.is_admin ? "admin" : "catalog");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const submitRegister = async (event) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const response = await api.register(register);
      setUser(response.client);
      setPage("catalog");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="page narrow">
      <div className="auth-card card">
        <div className="tabs">
          <button className={mode === "login" ? "active" : ""} onClick={() => setMode("login")}>
            Вхід
          </button>
          <button className={mode === "register" ? "active" : ""} onClick={() => setMode("register")}>
            Реєстрація
          </button>
        </div>
        {error && <div className="alert error">{error}</div>}

        {mode === "login" ? (
          <form className="form" onSubmit={submitLogin}>
            <label>Email<input type="email" required value={login.email} onChange={(e) => setLogin({ ...login, email: e.target.value })} /></label>
            <label>Пароль<input type="password" required value={login.password} onChange={(e) => setLogin({ ...login, password: e.target.value })} /></label>
            <button className="button primary" disabled={loading}>{loading ? "Вхід..." : "Увійти"}</button>
          </form>
        ) : (
          <form className="form" onSubmit={submitRegister}>
            <label>ПІБ<input required minLength="2" value={register.full_name} onChange={(e) => setRegister({ ...register, full_name: e.target.value })} /></label>
            <label>Адреса<input required minLength="3" value={register.address} onChange={(e) => setRegister({ ...register, address: e.target.value })} /></label>
            <label>Телефон<input required minLength="7" value={register.phone} onChange={(e) => setRegister({ ...register, phone: e.target.value })} /></label>
            <label>Email<input type="email" required value={register.email} onChange={(e) => setRegister({ ...register, email: e.target.value })} /></label>
            <label>Пароль<input type="password" required minLength="6" value={register.password} onChange={(e) => setRegister({ ...register, password: e.target.value })} /></label>
            <button className="button primary" disabled={loading}>{loading ? "Реєстрація..." : "Зареєструватися"}</button>
          </form>
        )}
      </div>
    </main>
  );
}
