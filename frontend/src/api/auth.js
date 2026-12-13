/**
 * Authentication API helpers bound to FastAPI `/api/auth/*` endpoints.
 */

import { apiRequest } from "./client.js";

/**
 * Register a new standard user account (`POST /api/auth/register`).
 */
export function registerUser({ full_name, email, password }) {
  return apiRequest("/auth/register", {
    method: "POST",
    body: {
      full_name: full_name.trim(),
      email: email.trim(),
      password,
    },
  });
}

/**
 * Authenticate an existing user and retrieve `{ access_token, token_type, user }`
 * (`POST /api/auth/login`).
 */
export function loginUser({ email, password }) {
  return apiRequest("/auth/login", {
    method: "POST",
    body: {
      email: email.trim(),
      password,
    },
  });
}
