# Plan: Task 061 — transfer to operator в funnel-statistics

## Scope
- В агрегаты воронки (`get_funnel_summary_rows`, `get_funnel_daily_rows`) добавить подсчёт уникальных interactions с `is_transfered_to_operator = true` (distinct по `interaction.id`, как у `start_count` / `active_count`).
- В ответ `GET /interactions/dashboard/funnel-statistics` добавить:
  - `transfered_to_operator_count` и `transfered_to_operator_rate_percent` в каждом элементе `summary` и `daily` (`FunnelStatItem` / `FunnelDailyItem`).
  - В блок `total` (`FunnelTotals`): суммарный count по summary-строкам и процент `sum(transfer) / sum(start_count) * 100` (через `_safe_pct`).
- Миграции БД не нужны — колонка уже есть (`interaction.is_transfered_to_operator`).

## Files
- `app/infra/db/repositories/dashboard.py` — SQL-агрегаты.
- `app/schemas/dashboard.py` — поля схемы funnel.
- `app/services/dashboard.py` — маппинг строк и totals.
- `tests/test_dashboard.py` — тесты сервиса и API-структуры.

## Verification (WSL)
- `poetry run ruff format --check .`
- `poetry run ruff check .`
- `poetry run mypy .` (или принятый в репо таргет)
- `poetry run pytest`

## Risks / rollback
- Низкий риск: только расширение ответа API; откат — revert коммита.

## Git
- Ветка: `feat/add-transfer-to-operator-funnel`
- MR по `docs/mr/format.md`; в описании — ссылка на этот план.
