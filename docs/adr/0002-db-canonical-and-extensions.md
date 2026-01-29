# ADR-0002: DB Model — Canonical Core + Extensions + Event Log + Aggregates

Status: Accepted

Context
We need unified analytics while supporting multiple engines/CRMs and realtime history.

Decision
Use:
- call_core as canonical fact table
- 1:1 meta tables per variability axis (engine/CRM)
- immutable call_event_log for history and realtime
- agg_* tables for dashboards

Consequences
+ Predictable queries and indexes (JOIN over jsonb filtering)
+ Easy addition of new engine/CRM types
- More tables and joins than single-table design
