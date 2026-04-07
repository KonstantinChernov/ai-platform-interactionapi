# Plan: Task 062 — «compilation» в daily funnel-statistics

## Scope
- В `GET /interactions/dashboard/funnel-statistics` в массиве `daily` после всех строк кампаний за календарный день добавляется строка с `campaign_name="compilation"`.
- Поля той же формы, что у `FunnelDailyItem` / остальных кампаний: счётчики — сумма по всем кампаниям за эту дату; `active_rate_percent`, `transfered_to_operator_rate_percent`, `cr_ppot_percent` — через `_safe_pct` от сумм (как при агрегации вручную).
- `summary` и `total` не меняются (задача только про daily).
- Схема Pydantic не требует новых полей; уточнить докстринг `FunnelDailyItem` про синтетическую строку.

## Files
- `app/services/dashboard.py` — агрегация и вставка строк `compilation` после группировки по дате (порядок: кампании по имени, затем `compilation`).
- `app/schemas/dashboard.py` — краткое описание в докстринге.
- `tests/test_dashboard.py` — тесты сервиса (мок `get_funnel_daily_rows`, проверка сумм и процентов; несколько дат).
- `.cursor/tasks/062-add-compilation-to-dayly-funnel.md` — включить в коммит.

## Verification (WSL)
- `cd /mnt/c/Users/aleksandr.serov/PycharmProjects/ai.platform.interactionapi && poetry run ruff format --check .`
- `poetry run ruff check .`
- `poetry run mypy .` (или таргет репозитория)
- `poetry run pytest`

## Risks / rollback
- Низкий риск: расширение только списка `daily`; откат — revert коммита.
- Коллизия имён: если канал в БД назван `compilation`, в `daily` будет две строки с одним именем; допустимый крайний случай.

## Git
- Ветка: `feat/add-compilation-daily-funnel`
- MR по `docs/mr/format.md`; в описании — ссылка на этот план.
