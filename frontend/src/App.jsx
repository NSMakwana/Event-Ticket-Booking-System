/**
 * Root React application shell placeholder.
 *
 * TODO (TDD): Wire AuthProvider, BrowserRouter, Navbar, and route definitions
 * (`/events`, `/login`, `/register`, `/bookings`, `/admin/events`) per specs/03-UI-behavior.md.
 */
export default function App() {
  return (
    <main className="min-h-screen flex items-center justify-center p-6">
      <div className="text-center space-y-2">
        <h1 className="text-2xl font-semibold text-slate-900">
          Event Ticket Booking System
        </h1>
        <p className="text-sm text-slate-600">
          Application shell initialized. Feature views pending TDD implementation.
        </p>
      </div>
    </main>
  );
}
