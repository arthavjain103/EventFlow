import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { api, AUTH_EXPIRED_EVENT, getToken, setToken } from '../lib/api';

const AuthContext = createContext(null);
const USER_KEY = 'eventflow_user';

function loadStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(loadStoredUser);
  const [checking, setChecking] = useState(() => Boolean(getToken()));

  const persistUser = useCallback((u) => {
    setUser(u);
    try {
      if (u) localStorage.setItem(USER_KEY, JSON.stringify(u));
      else localStorage.removeItem(USER_KEY);
    } catch {
      /* ignore storage failures */
    }
  }, []);

  const logout = useCallback(() => {
    setToken(null);
    persistUser(null);
  }, [persistUser]);

  // Validate a persisted token once on load; drop it if the API rejects it.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      if (!getToken()) return;
      try {
        const me = await api.auth.me();
        if (!cancelled) persistUser(me);
      } catch {
        if (!cancelled) logout();
      } finally {
        if (!cancelled) setChecking(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [logout, persistUser]);

  // Any API 401 (expired token) clears the session centrally.
  useEffect(() => {
    const onExpired = () => {
      setToken(null);
      persistUser(null);
    };
    window.addEventListener(AUTH_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, onExpired);
  }, [persistUser]);

  const login = useCallback(
    async (email, password) => {
      const { access_token } = await api.auth.login({ email, password });
      setToken(access_token);
      const me = await api.auth.me();
      persistUser(me);
      return me;
    },
    [persistUser],
  );

  const register = useCallback(async (payload) => {
    return api.auth.register(payload);
  }, []);

  const value = useMemo(
    () => ({
      user,
      token: getToken(),
      isAuthenticated: Boolean(user),
      isAdmin: user?.role === 'admin',
      checking,
      login,
      register,
      logout,
    }),
    [user, checking, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
}
