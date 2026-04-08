## Scope & Assumptions
- Перевести `start_date`/`end_date` во всех dashboard endpoint'ах на тип `datetime` (парсинг query и echo в response `date_range`) по аналогии с `interactions`.
- Не меняем бизнес-логику фильтрации в репозитории; меняем только типизацию/контракт API и связанные тесты.
- Предполагаю, что формат datetime должен поддерживать ISO 8601, как стандартный парсинг FastAPI/Pydantic.

## Files to Change
- `app/api/dashboard.py`
- `app/schemas/dashboard.py`
- `tests/test_dashboard.py`

## Commands to Run
- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`
- `pytest --cov`

## Risks / Rollback
- Риск: существующие клиенты, отправляющие только `YYYY-MM-DD`, могут получить 400, если datetime обязателен строго.
- Если потребуется обратная совместимость, откат — вернуть `date` или расширить тип до `datetime | date`.
