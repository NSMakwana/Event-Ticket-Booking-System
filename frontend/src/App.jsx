import { Ticket } from "lucide-react";
import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";

import { AuthProvider } from "./context/AuthContext.jsx";
import AdminEventsPage from "./pages/AdminEventsPage.jsx";
import EventsDashboardPage from "./pages/EventsDashboardPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import MyBookingsPage from "./pages/MyBookingsPage.jsx";
import RegisterPage from "./pages/RegisterPage.jsx";

/**
 * Primary route tree matching `/`, `/login`, `/register`, `/my-bookings`, and `/admin`
 * alongside legacy spec redirect aliases.
 */
export function AppRoutes() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-2 font-semibold text-slate-900">
            <Ticket className="h-5 w-5 text-indigo-600" aria-hidden="true" />
            <span>EventTix</span>
          </Link>
        </div>
      </header>

      <main>
        <Routes>
          <Route path="/" element={<EventsDashboardPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/my-bookings" element={<MyBookingsPage />} />
          <Route path="/admin" element={<AdminEventsPage />} />

          {/* Redirect aliases aligned with specs/03-UI-behavior.md */}
          <Route path="/events" element={<Navigate to="/" replace />} />
          <Route path="/bookings" element={<Navigate to="/my-bookings" replace />} />
          <Route path="/admin/events" element={<Navigate to="/admin" replace />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}

/**
 * Root React application wrapped with AuthProvider and BrowserRouter.
 */
export default function App() {
  return (
    <BrowserRouter
      future={{ v7_startTransition: true, v7_relativeSplatPath: true }}
    >
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
