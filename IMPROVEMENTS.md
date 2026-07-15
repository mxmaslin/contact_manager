# Рекомендации по развитию (не реализовано)

## Архитектура / DDD

Текущая flat-структура (`main.py` + `models.py`) достаточна для одной таблицы. При росте:

- `domain/` — entity `PhoneAddress`, value object `PhoneNumber` с валидацией E.164.
- `application/` — use cases `GetAddress`, `RegisterPhone`.
- `infrastructure/` — SQLAlchemy repository.

## Надёжность

- **Alembic migrations** вместо `create_all` в lifespan (zero-downtime deploy).
- `/ready` уже добавлен; в K8s использовать для readiness probe.
- Retry на transient DB errors (connection pool pre_ping).

## Observability

- Structured logging (JSON) вместо plain logger.
- Prometheus metrics: `http_requests_total`, latency histogram.

## CI/CD

- CI добавлен (`.github/workflows/ci.yml`); опционально ruff/mypy job.

## API

- Версионирование `/api/v1/phone/...`.
- Pagination при появлении list endpoint.

## Исправлено в этом review

- Загрузка `.env` из корня проекта (раньше ошибочно искался `.env.example` на уровень выше).
- Эндпоинт `GET /health` с проверкой PostgreSQL.
- Логирование вместо `print` в lifespan.
