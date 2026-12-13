import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import Navbar from "./components/Navbar.jsx";
import { AuthProvider } from "./context/AuthContext.jsx";
import AdminEventsPage from "./pages/AdminEventsPage.jsx";
import EventsDashboardPage from "./pages/EventsDashboardPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import MyBookingsPage from "./pages/MyBookingsPage.jsx";
import RegisterPage from "./pages/RegisterPage.jsx";
import AdminRoute from "./routes/AdminRoute.jsx";
import ProtectedRoute from "./routes/ProtectedRoute.jsx";

/**
 * Primary route tree matching `/`, `/login`, `/register`, `/my-bookings`, and `/admin`
 * alongside legacy spec redirect aliases.
 */
export function AppRoutes() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Navbar />

      <main>
        <Routes>
          <Route path="/" element={<EventsDashboardPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          <Route
            path="/my-bookings"
            element={
              <ProtectedRoute>
                <MyBookingsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin"
            element={
              <AdminRoute>
                <AdminEventsPage />
              </AdminRoute>
            }
          />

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
