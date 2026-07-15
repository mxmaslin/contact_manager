# Contact Manager API

## О проекте

Небольшой REST-микросервис **справочника «телефон → адрес»** — типичный building block в e-commerce и логистике: курьер или CRM по номеру клиента получает актуальный адрес доставки. Реализован как **тестовое задание** с полным CRUD, Docker Compose и pytest-покрытием.

## Какую задачу решает

Централизованное хранение связки **номер телефона (PK) + адрес**:

- **GET** `/phone/{phone}` — быстрый lookup при оформлении заказа или звонке оператора;
- **POST** — регистрация нового клиента (409 при дубликате телефона);
- **PUT** — смена адреса (переезд, новый пункт выдачи);
- **DELETE** — удаление устаревших записей;
- **GET** `/health` — liveness/readiness (проверка PostgreSQL).

Телефон — естественный идентификатор клиента в RU-контексте; один сервис изолирует справочник от монолита заказов.

## Как устроено

```
Client → FastAPI (main.py, Pydantic schemas)
       → SQLAlchemy async session (database.py)
       → PostgreSQL (models.PhoneAddress: phone PK, address)
```

Один процесс API: при старте создаёт таблицы (`lifespan`), все операции — async через `AsyncSession`. Health check PostgreSQL в docker-compose перед поднятием API.

## Стек и почему

| Технология | Зачем |
|------------|-------|
| **FastAPI** | Авто OpenAPI/Swagger, Pydantic-валидация, async из коробки — быстрый scaffold для микросервиса |
| **PostgreSQL** | Надёжное хранение, уникальный индекс на `phone`, транзакции при CRUD |
| **SQLAlchemy 2.0 async** | Неблокирующий I/O под concurrent запросами; ORM без лишней сложности для одной таблицы |
| **Docker Compose** | Один `docker-compose up` — API + Postgres с healthcheck |
| **pytest + httpx** | API-тесты против реальной БД (отдельная `contact_manager_test`) |

## Быстрый старт

### Запуск с Docker Compose (рекомендуется)

1. Клонируйте репозиторий или скопируйте файлы проекта

2. Запустите сервисы:
```bash
docker-compose up -d
```

3. Сервис будет доступен по адресу: `http://localhost:8000`

4. Документация API доступна по адресу: `http://localhost:8000/docs`

### Запуск без Docker

1. Установите зависимости:
```bash
pip install -r requirements.txt
```

2. Запустите PostgreSQL (если не установлен локально):
```bash
# Используя Docker
docker run -d -p 5432:5432 \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=contact_manager \
  postgres:15-alpine
```

3. Запустите приложение:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Эндпоинты

### 1. Получить адрес по номеру телефона

**GET** `/phone/{phone}`

Получает сохранённый адрес по номеру телефона.

**Параметры:**
- `phone` (path) - номер телефона

**Ответы:**
- `200 OK` - адрес найден
- `404 Not Found` - телефон не найден

**Пример запроса:**
```bash
curl http://localhost:8000/phone/+79991234567
```

**Пример ответа:**
```json
{
  "phone": "+79991234567",
  "address": "г. Москва, ул. Ленина, д. 1"
}
```

### 2. Создать новую связку телефон-адрес

**POST** `/phone`

Регистрирует новую связку телефон-адрес в системе.

**Тело запроса (JSON):**
```json
{
  "phone": "+79991234567",
  "address": "г. Москва, ул. Ленина, д. 1"
}
```

**Ответы:**
- `201 Created` - запись успешно создана
- `409 Conflict` - телефон уже существует

**Пример запроса:**
```bash
curl -X POST http://localhost:8000/phone \
  -H "Content-Type: application/json" \
  -d '{"phone": "+79991234567", "address": "г. Москва, ул. Ленина, д. 1"}'
```

### 3. Обновить адрес для телефона

**PUT** `/phone/{phone}`

Актуализирует адрес для указанного номера телефона.

**Параметры:**
- `phone` (path) - номер телефона

**Тело запроса (JSON):**
```json
{
  "address": "г. Санкт-Петербург, Невский пр., д. 28"
}
```

**Ответы:**
- `200 OK` - адрес успешно обновлён
- `404 Not Found` - телефон не найден

**Пример запроса:**
```bash
curl -X PUT http://localhost:8000/phone/+79991234567 \
  -H "Content-Type: application/json" \
  -d '{"address": "г. Санкт-Петербург, Невский пр., д. 28"}'
```

### 4. Удалить запись

**DELETE** `/phone/{phone}`

Удаляет запись из системы.

**Параметры:**
- `phone` (path) - номер телефона

**Ответы:**
- `204 No Content` - запись успешно удалена
- `404 Not Found` - запись не найдена

**Пример запроса:**
```bash
curl -X DELETE http://localhost:8000/phone/+79991234567
```

## Структура проекта

```
contact_manager/
├── main.py              # Основной файл приложения FastAPI
├── database.py          # Настройка подключения к PostgreSQL
├── models.py            # Модели базы данных SQLAlchemy
├── requirements.txt     # Зависимости Python
├── Dockerfile          # Конфигурация Docker образа
├── docker-compose.yml  # Конфигурация Docker Compose
├── .env                # Переменные окружения (создайте из .env.example)
├── .env.example        # Пример файла переменных окружения
├── conftest.py        # Конфигурация pytest
├── test_api.py        # Тесты API
├── pytest.ini         # Настройки pytest
└── README.md           # Документация проекта
```

## Переменные окружения

Приложение использует файл `.env` для конфигурации. Создайте файл `.env` на основе `.env.example`:

```bash
cp .env.example .env
```

Для приложения используются следующие переменные окружения:

- `DB_HOST` - хост PostgreSQL (по умолчанию: `localhost`)
- `DB_PORT` - порт PostgreSQL (по умолчанию: `5432`)
- `DB_USER` - пользователь PostgreSQL (по умолчанию: `postgres`)
- `DB_PASSWORD` - пароль PostgreSQL (по умолчанию: `postgres`)
- `DB_NAME` - имя базы данных (по умолчанию: `contact_manager`)

Для тестов используются дополнительные переменные:
- `TEST_DB_HOST` - хост PostgreSQL для тестов (по умолчанию: `localhost`)
- `TEST_DB_PORT` - порт PostgreSQL для тестов (по умолчанию: `5432`)
- `TEST_DB_USER` - пользователь PostgreSQL для тестов (по умолчанию: `postgres`)
- `TEST_DB_PASSWORD` - пароль PostgreSQL для тестов (по умолчанию: `postgres`)
- `TEST_DB_NAME` - имя тестовой базы данных (по умолчанию: `contact_manager_test`)

В Docker Compose эти переменные настроены автоматически.

## Особенности реализации

1. **Обработка ошибок**: Все эндпоинты возвращают соответствующие HTTP статус-коды
2. **Валидация данных**: Используется Pydantic для валидации входных данных
3. **Автоматическая документация**: FastAPI генерирует интерактивную документацию Swagger UI
4. **Health checks**: PostgreSQL контейнер имеет health check для обеспечения готовности перед запуском API
5. **Асинхронная работа с БД**: Используется SQLAlchemy async для неблокирующих операций с базой данных
6. **Переменные окружения**: Конфигурация через `.env` файл с использованием `python-dotenv`
7. **Тестирование**: Полное покрытие тестами с использованием pytest и httpx
8. **ORM**: Использование SQLAlchemy для работы с базой данных через объектно-реляционное отображение

## Тестирование

### Запуск тестов pytest

Перед запуском тестов убедитесь, что PostgreSQL запущен и доступен:

```bash
# Запуск PostgreSQL (если не запущен)
docker run -d -p 5432:5432 \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=contact_manager_test \
  postgres:15-alpine
```

Запуск всех тестов:
```bash
pytest
```

Запуск с подробным выводом:
```bash
pytest -v
```

Запуск конкретного теста:
```bash
pytest test_api.py::TestGetAddress::test_get_address_success
```

Запуск тестов с покрытием:
```bash
pytest --cov=main --cov-report=html
```

### Структура тестов

Тесты покрывают все эндпоинты API:
- **TestGetAddress** - тесты получения адреса по телефону
- **TestCreatePhoneAddress** - тесты создания новых записей
- **TestUpdatePhoneAddress** - тесты обновления адресов
- **TestDeletePhoneAddress** - тесты удаления записей
- **TestIntegration** - интеграционные тесты полного цикла
- **TestRootEndpoint** - тесты корневого эндпоинта

Тесты используют отдельную базу данных PostgreSQL (TEST_DB_NAME=contact_manager_test) и автоматически создают/удаляют таблицы перед и после каждого теста.

### Использование Swagger UI

Откройте браузер и перейдите на `http://localhost:8000/docs` для интерактивного тестирования API.

### Использование curl

Примеры запросов приведены в разделе "API Эндпоинты" выше.

### Полный цикл тестирования

```bash
# 1. Создание записи
curl -X POST http://localhost:8000/phone \
  -H "Content-Type: application/json" \
  -d '{"phone": "+79991234567", "address": "г. Москва, ул. Ленина, д. 1"}'

# 2. Получение записи
curl http://localhost:8000/phone/+79991234567

# 3. Обновление записи
curl -X PUT http://localhost:8000/phone/+79991234567 \
  -H "Content-Type: application/json" \
  -d '{"address": "г. Санкт-Петербург, Невский пр., д. 28"}'

# 4. Удаление записи
curl -X DELETE http://localhost:8000/phone/+79991234567
```

## Остановка сервисов

```bash
docker-compose down
```

Для удаления данных PostgreSQL:
```bash
docker-compose down -v
```

## Производительность

- PostgreSQL обеспечивает надёжное хранение данных с поддержкой транзакций
- FastAPI использует асинхронную обработку запросов
- SQLAlchemy async обеспечивает неблокирующие операции с базой данных
- Индексы на поле phone обеспечивают быстрый поиск записей
