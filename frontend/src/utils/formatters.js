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

export function formatCurrency(amount) {
  const numeric = Number(amount);
  if (!Number.isFinite(numeric)) {
    return "$0.00";
  }
  return `$${numeric.toFixed(2)}`;
}

export function formatTicketPrice(price) {
  const numeric = Number(price);
  if (!Number.isFinite(numeric) || numeric === 0) {
    return "Free";
  }
  return formatCurrency(numeric);
}
