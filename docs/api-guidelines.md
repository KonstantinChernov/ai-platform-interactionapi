# API Guidelines

## Validation & Errors
- All request inputs are validated by Pydantic schemas.
- Validation errors for client parameters MUST return HTTP 400.

Error envelope (recommended):
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request parameters",
    "details": { ... }
  }
}

## Request ID
- Each request has a request ID in the headers. This ID must be included in any request to another service and also included in the response headers.

## OpenAPI / Swagger
- OpenAPI must reflect current behavior.
- Every endpoint must document:
  - required headers (correlation id)
  - possible error responses (400 validation, 500 internal)
