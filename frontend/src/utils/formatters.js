/**
 * Shared date/time and monetary formatting helpers across Event and Booking views.
 */

export function formatDateTime(isoString) {
  if (!isoString) {
    return "";
  }
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) {
    return isoString;
  }
  return parsed.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

const inrFormatter = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export function formatCurrency(amount) {
  const numeric = Number(amount);
  if (!Number.isFinite(numeric)) {
    return inrFormatter.format(0);
  }
  return inrFormatter.format(numeric);
}

export function formatTicketPrice(price) {
  const numeric = Number(price);
  if (!Number.isFinite(numeric) || numeric === 0) {
    return "Free";
  }
  return formatCurrency(numeric);
}

/**
 * Convert a UTC ISO-8601 string into `YYYY-MM-DDTHH:mm` local time for `<input type="datetime-local">`.
 */
export function toLocalDateTimeInputValue(isoString) {
  if (!isoString) {
    return "";
  }
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return "";
  }
  const pad = (value) => String(value).padStart(2, "0");
  const year = date.getFullYear();
  const month = pad(date.getMonth() + 1);
  const day = pad(date.getDate());
  const hours = pad(date.getHours());
  const minutes = pad(date.getMinutes());
  return `${year}-${month}-${day}T${hours}:${minutes}`;
}

/**
 * Convert a local datetime input string (or ISO string) into a UTC ISO-8601 `Z` string.
 */
export function toUtcIsoString(localDateTime) {
  if (!localDateTime) {
    return null;
  }
  const parsed = new Date(localDateTime);
  if (Number.isNaN(parsed.getTime())) {
    return null;
  }
  return parsed.toISOString();
}
