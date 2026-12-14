import { useAuth } from "../context/AuthContext";

export default function Navbar({ page, setPage }) {
  const { user, isAdmin, logout } = useAuth();

  const navigate = (nextPage) => {
    setPage(nextPage);
    window.scrollTo(0, 0);
  };

  return (
    <nav className="navbar">
      <button className="brand" onClick={() => navigate(user ? "catalog" : "auth")}>
        AutoRent
      </button>
      <div className="nav-links">
        {!user && (
          <button className={page === "auth" ? "active" : ""} onClick={() => navigate("auth")}>
            Вхід / Реєстрація
          </button>
        )}
        {user && !isAdmin && (
          <>
            <button className={page === "catalog" ? "active" : ""} onClick={() => navigate("catalog")}>
              Автопарк
            </button>
            <button className={page === "rentals" ? "active" : ""} onClick={() => navigate("rentals")}>
              Мої угоди
            </button>
          </>
        )}
        {isAdmin && (
          <>
            <button className={page === "admin" ? "active" : ""} onClick={() => navigate("admin")}>
              Адмін-панель
            </button>
            <button className={page === "reports" ? "active" : ""} onClick={() => navigate("reports")}>
              Звіти
            </button>
          </>
        )}
      </div>
      {user && (
        <div className="nav-user">
          <span>{user.full_name}</span>
          <button
            className="button ghost"
            onClick={() => {
              logout();
              navigate("auth");
            }}
          >
            Вийти
          </button>
        </div>
      )}
    </nav>
  );
}
