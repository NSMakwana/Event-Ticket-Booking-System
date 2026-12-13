import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "../context/AuthContext.jsx";

/**
 * Route guard permitting access only to authenticated admin users (`role === "admin"`).
 */
export default function AdminRoute({ children }) {
  const { isAuthenticated, isAdmin } = useAuth();
  const location = useLocation();

  if (!isAuthenticated) {
    return (
      <Navigate
        to="/login"
        state={{ from: `${location.pathname}${location.search}` }}
        replace
      />
    );
  }

  if (!isAdmin) {
    return (
      <Navigate
        to="/"
        state={{ notice: "Admin access required." }}
        replace
      />
    );
  }

  return children ?? <Outlet />;
}
