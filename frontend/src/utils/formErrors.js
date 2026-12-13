/**
 * Maps FastAPI 422 `ApiError.errors[]` entries into `{ [fieldName]: message }`.
 */
export function mapValidationErrors(error) {
  const fieldErrors = {};
  if (!error || !Array.isArray(error.errors)) {
    return fieldErrors;
  }
  for (const item of error.errors) {
    if (!item || typeof item.field !== "string") {
      continue;
    }
    const rawParts = item.field.split(".");
    const fieldName = rawParts[rawParts.length - 1];
    if (fieldName && !fieldErrors[fieldName]) {
      fieldErrors[fieldName] = item.message || "Invalid value.";
    }
  }
  return fieldErrors;
}
