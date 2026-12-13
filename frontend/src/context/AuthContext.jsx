import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import {
  clearStoredAuth,
  getStoredToken,
  getStoredUser,
  registerUnauthorizedHandler,
  setStoredAuth,
} from "../api/client.js";

/**
 * Authentication React context skeleton managing JWT token, user state,
 * localStorage persistence, and global 401 session expiration handling.
 */
export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken());
  const [user, setUser] = useState(() => getStoredUser());
  const [sessionMessage, setSessionMessage] = useState(null);

  const loginSession = useCallback(
    ({ access_token: accessToken, token: explicitToken, user: nextUser }) => {
      const resolvedToken = accessToken ?? explicitToken ?? null;
      setStoredAuth({ accessToken: resolvedToken, user: nextUser });
      setToken(resolvedToken);
      setUser(nextUser || null);
      setSessionMessage(null);
    },
    []
  );

  const logout = useCallback((message = null) => {
    clearStoredAuth();
    setToken(null);
    setUser(null);
    setSessionMessage(message);
  }, []);

  const clearSessionMessage = useCallback(() => {
    setSessionMessage(null);
  }, []);

  useEffect(() => {
    return registerUnauthorizedHandler(() => {
      logout("Session expired. Please log in again.");
    });
  }, [logout]);

  const value = useMemo(
    () => ({
      token,
      user,
      isAuthenticated: Boolean(token && user),
      isAdmin: user?.role === "admin",
      sessionMessage,
      loginSession,
      logout,
      clearSessionMessage,
    }),
    [token, user, sessionMessage, loginSession, logout, clearSessionMessage]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return context;
}
