import { Calendar, LogOut, ShieldCheck, Ticket, User } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext.jsx";

/**
 * Global responsive navigation header displaying role-aware navigation links.
 */
export default function Navbar() {
  const { user, isAuthenticated, isAdmin, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <header className="border-b border-slate-200 bg-white shadow-sm">
      <nav
        aria-label="Primary navigation"
        className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6"
      >
        <div className="flex items-center gap-6">
          <Link
            to="/"
            className="flex items-center gap-2 text-lg font-bold tracking-tight text-slate-900 hover:text-indigo-600"
          >
            <Ticket className="h-5 w-5 text-indigo-600" aria-hidden="true" />
            <span>EventTix</span>
          </Link>

          <Link
            to="/"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-700 hover:text-indigo-600"
          >
            <Calendar className="h-4 w-4" aria-hidden="true" />
            <span>Events</span>
          </Link>
        </div>

        <div className="flex flex-wrap items-center gap-3 sm:gap-4">
          {!isAuthenticated ? (
            <>
              <Link
                to="/login"
                className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-100 hover:text-slate-900"
              >
                Login
              </Link>
              <Link
                to="/register"
                className="rounded-lg bg-indigo-600 px-3.5 py-1.5 text-sm font-medium text-white shadow-sm transition hover:bg-indigo-700"
              >
                Register
              </Link>
            </>
          ) : (
            <>
              <Link
                to="/my-bookings"
                className="text-sm font-medium text-slate-700 transition hover:text-indigo-600"
              >
                My Bookings
              </Link>

              {isAdmin && (
                <Link
                  to="/admin"
                  className="inline-flex items-center gap-1 text-sm font-medium text-indigo-700 transition hover:text-indigo-900"
                >
                  <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                  <span>Admin</span>
                </Link>
              )}

              <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-sm text-slate-700">
                <User className="h-4 w-4 text-slate-500" aria-hidden="true" />
                <span className="font-medium text-slate-900">
                  {user?.full_name || user?.email}
                </span>
              </div>

              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-100 hover:text-slate-900"
              >
                <LogOut className="h-4 w-4" aria-hidden="true" />
                <span>Logout</span>
              </button>
            </>
          )}
        </div>
      </nav>
    </header>
  );
}
