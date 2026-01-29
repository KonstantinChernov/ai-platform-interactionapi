# Logging & Correlation ID

## Request ID
- the service has a pass-through request ID in headers
- Accepted sources (priority):
  1) X-Request-Id header

Propagation:
- include request_id in:
  - all logs
  - event_log rows (where relevant)
  - downstream HTTP calls headers

## Logging
- Structured logs (JSON)
- Required fields:
  - timestamp
  - level
  - service
  - request_id
  - operation (endpoint or use-case)
  - duration_ms
  - error_code (if any)

API layer logs:
- request received (minimal)
- response sent (status + duration)

Service layer logs:
- start/end of use-case
- key decisions and failures (no PII in logs)
