import { RotateCcw, Search } from "lucide-react";
import { useState } from "react";

const INITIAL_FILTERS = {
  name: "",
  venue: "",
  category: "",
  start_date: "",
  end_date: "",
  min_price: "",
  max_price: "",
};

/**
 * Multi-filter search bar aligned with `GET /api/events/search` parameters.
 */
export default function EventFilters({ onSearch, onReset, isSearching = false }) {
  const [filters, setFilters] = useState(INITIAL_FILTERS);

  function updateField(field) {
    return (event) => {
      const { value } = event.target;
      setFilters((prev) => ({ ...prev, [field]: value }));
    };
  }

  function getValidationError() {
    if (
      filters.start_date &&
      filters.end_date &&
      new Date(filters.start_date) > new Date(filters.end_date)
    ) {
      return "Start date must be before or equal to end date.";
    }
    if (filters.min_price !== "" && Number(filters.min_price) < 0) {
      return "Min price cannot be negative.";
    }
    if (filters.max_price !== "" && Number(filters.max_price) < 0) {
      return "Max price cannot be negative.";
    }
    if (
      filters.min_price !== "" &&
      filters.max_price !== "" &&
      Number(filters.min_price) > Number(filters.max_price)
    ) {
      return "Min price cannot exceed max price.";
    }
    return "";
  }

  const validationError = getValidationError();

  function handleSubmit(event) {
    event.preventDefault();
    if (validationError) {
      return;
    }
    onSearch(filters);
  }

  function handleReset() {
    setFilters(INITIAL_FILTERS);
    onReset();
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
    >
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label
            htmlFor="filter-name"
            className="block text-xs font-medium uppercase tracking-wide text-slate-600"
          >
            Event Name
          </label>
          <input
            id="filter-name"
            name="name"
            type="text"
            value={filters.name}
            onChange={updateField("name")}
            placeholder="Search by name"
            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label
            htmlFor="filter-venue"
            className="block text-xs font-medium uppercase tracking-wide text-slate-600"
          >
            Venue
          </label>
          <input
            id="filter-venue"
            name="venue"
            type="text"
            value={filters.venue}
            onChange={updateField("venue")}
            placeholder="Search by venue"
            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label
            htmlFor="filter-category"
            className="block text-xs font-medium uppercase tracking-wide text-slate-600"
          >
            Category
          </label>
          <select
            id="filter-category"
            name="category"
            value={filters.category}
            onChange={updateField("category")}
            className="mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          >
            <option value="">All Categories</option>
            <option value="concert">Concert</option>
            <option value="conference">Conference</option>
            <option value="sports">Sports</option>
            <option value="theatre">Theatre</option>
          </select>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label
              htmlFor="filter-min-price"
              className="block text-xs font-medium uppercase tracking-wide text-slate-600"
            >
              Min Price
            </label>
            <input
              id="filter-min-price"
              name="min_price"
              type="number"
              min="0"
              step="0.01"
              value={filters.min_price}
              onChange={updateField("min_price")}
              placeholder="0"
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label
              htmlFor="filter-max-price"
              className="block text-xs font-medium uppercase tracking-wide text-slate-600"
            >
              Max Price
            </label>
            <input
              id="filter-max-price"
              name="max_price"
              type="number"
              min="0"
              step="0.01"
              value={filters.max_price}
              onChange={updateField("max_price")}
              placeholder="Any"
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
          </div>
        </div>

        <div className="sm:col-span-2 lg:col-span-2">
          <label
            htmlFor="filter-start-date"
            className="block text-xs font-medium uppercase tracking-wide text-slate-600"
          >
            Start Date
          </label>
          <input
            id="filter-start-date"
            name="start_date"
            type="datetime-local"
            value={filters.start_date}
            onChange={updateField("start_date")}
            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
        </div>

        <div className="sm:col-span-2 lg:col-span-2">
          <label
            htmlFor="filter-end-date"
            className="block text-xs font-medium uppercase tracking-wide text-slate-600"
          >
            End Date
          </label>
          <input
            id="filter-end-date"
            name="end_date"
            type="datetime-local"
            value={filters.end_date}
            onChange={updateField("end_date")}
            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
        </div>
      </div>

      {validationError && (
        <p role="alert" className="mt-3 text-sm text-red-600">
          {validationError}
        </p>
      )}

      <div className="mt-4 flex flex-wrap items-center justify-end gap-3">
        <button
          type="button"
          onClick={handleReset}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
        >
          <RotateCcw className="h-4 w-4" aria-hidden="true" />
          <span>Reset Filters</span>
        </button>

        <button
          type="submit"
          disabled={Boolean(validationError) || isSearching}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <Search className="h-4 w-4" aria-hidden="true" />
          <span>Search</span>
        </button>
      </div>
    </form>
  );
}
