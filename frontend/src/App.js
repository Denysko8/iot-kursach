import { useState } from "react";
import "./App.css";
import { AuthProvider, useAuth } from "./context/AuthContext";
import Navbar from "./components/Navbar";
import AuthPage from "./pages/AuthPage";
import CatalogPage from "./pages/CatalogPage";
import MyRentalsPage from "./pages/MyRentalsPage";
import AdminPage from "./pages/AdminPage";
import ReportsPage from "./pages/ReportsPage";

function AppShell() {
  const { user, isAdmin } = useAuth();
  const [page, setPage] = useState(() =>
    user ? (user.is_admin ? "admin" : "catalog") : "auth"
  );

  let content = <AuthPage setPage={setPage} />;
  if (user && !isAdmin && page === "catalog") content = <CatalogPage setPage={setPage} />;
  if (user && !isAdmin && page === "rentals") content = <MyRentalsPage />;
  if (isAdmin && page === "admin") content = <AdminPage />;
  if (isAdmin && page === "reports") content = <ReportsPage />;

  return (
    <>
      <Navbar page={page} setPage={setPage} />
      {content}
    </>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppShell />
    </AuthProvider>
  );
}
