/**
 * Deployment-ready HTTP API client configured for local Vite proxy (`/api`)
 * and production `VITE_API_BASE_URL` builds, normalized to FastAPI's error contract.
 */

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");

const TOKEN_STORAGE_KEY = "event_booking_access_token";
const USER_STORAGE_KEY = "event_booking_user";

let unauthorizedHandler = null;

/**
 * Structured API error normalized from FastAPI `{ detail, error_code, errors }` payloads.
 */
export class ApiError extends Error {
  constructor({ status, detail, errorCode, errors = [] }) {
    super(detail || "Request failed.");
    this.name = "ApiError";
    this.status = status;
    this.detail = detail || "Request failed.";
    this.errorCode = errorCode || `HTTP_${status || 0}`;
    this.errors = Array.isArray(errors) ? errors : [];
  }
}

export function getStoredToken() {
  try {
    return window.localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function getStoredUser() {
  try {
    const raw = window.localStorage.getItem(USER_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setStoredAuth({ accessToken, user }) {
  try {
    if (accessToken) {
      window.localStorage.setItem(TOKEN_STORAGE_KEY, accessToken);
    }
    if (user) {
      window.localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
    }
  } catch {
    // Ignore storage quota / privacy mode failures gracefully.
  }
}

export function clearStoredAuth() {
  try {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    window.localStorage.removeItem(USER_STORAGE_KEY);
  } catch {
    // Ignore storage errors gracefully.
  }
}

export function registerUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
  return () => {
    if (unauthorizedHandler === handler) {
      unauthorizedHandler = null;
    }
  };
}

function buildUrl(path) {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  if (API_BASE_URL.endsWith("/api") && normalizedPath.startsWith("/api/")) {
    return `${API_BASE_URL}${normalizedPath.slice(4)}`;
  }
  return `${API_BASE_URL}${normalizedPath}`;
}

function normalizeErrorPayload(status, payload) {
  if (payload && typeof payload === "object") {
    const detail =
      typeof payload.detail === "string"
        ? payload.detail
        : "Request failed. Please check your input.";
    return {
      status,
      detail,
      errorCode: payload.error_code || `HTTP_${status}`,
      errors: Array.isArray(payload.errors) ? payload.errors : [],
    };
  }
  return {
    status,
    detail: "Unexpected server response.",
    errorCode: `HTTP_${status}`,
    errors: [],
  };
}

export async function apiRequest(
  path,
  { method = "GET", body, headers = {}, token, signal } = {}
) {
  const authToken = token !== undefined ? token : getStoredToken();
  const requestHeaders = { ...headers };

  if (authToken) {
    requestHeaders.Authorization = `Bearer ${authToken}`;
  }

  let serializedBody;
  if (body !== undefined) {
    if (body instanceof FormData) {
      serializedBody = body;
    } else {
      requestHeaders["Content-Type"] = requestHeaders["Content-Type"] || "application/json";
      serializedBody = typeof body === "string" ? body : JSON.stringify(body);
    }
  }

  let response;
  try {
    response = await fetch(buildUrl(path), {
      method,
      headers: requestHeaders,
      body: serializedBody,
      signal,
    });
  } catch {
    throw new ApiError({
      status: 0,
      detail: "Unable to reach the server. Please check your connection.",
      errorCode: "NETWORK_ERROR",
      errors: [],
    });
  }

  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const data =
    response.status === 204
      ? null
      : isJson
        ? await response.json().catch(() => null)
        : await response.text().catch(() => null);

  if (!response.ok) {
    const normalized = normalizeErrorPayload(response.status, data);
    if (response.status === 401 && !path.includes("/auth/login")) {
      clearStoredAuth();
      if (typeof unauthorizedHandler === "function") {
        unauthorizedHandler(normalized);
      }
    }
    throw new ApiError(normalized);
  }

  return data;
}

export { API_BASE_URL };
