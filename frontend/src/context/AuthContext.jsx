import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

const AuthContext = createContext(null);
const STORAGE_KEY = "car_rental_session";

function readSession() {
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY));
    return stored?.access_token && stored?.user ? stored : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [session, setSessionState] = useState(readSession);
  const user = session?.user || null;

  const setSession = useCallback((authResponse) => {
    setSessionState({
      user: authResponse.client,
      access_token: authResponse.access_token,
    });
  }, []);

  const logout = useCallback(() => setSessionState(null), []);

  useEffect(() => {
    if (session) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    } else {
      localStorage.removeItem(STORAGE_KEY);
    }
  }, [session]);

  const value = useMemo(
    () => ({
      user,
      setSession,
      logout,
      isAdmin: Boolean(user?.is_admin),
      isClient: Boolean(user && !user.is_admin),
    }),
    [user, setSession, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}
