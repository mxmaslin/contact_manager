"""
Конфигурация pytest для тестирования Contact Manager API
"""

import asyncio
import os
from pathlib import Path

import factory
import pytest
import pytest_asyncio
from dotenv import load_dotenv
from faker import Faker
from httpx import AsyncClient
from pytest_factoryboy import register
from sqlalchemy.ext.asyncio import (AsyncSession, async_sessionmaker,
                                    create_async_engine)

from database import Base, get_db
from main import app
from models import PhoneAddress

# Загрузка переменных окружения (тестовые значения из .env / .env.example)
_root = Path(__file__).resolve().parent
load_dotenv(_root / ".env")
load_dotenv(_root / ".env.example", override=False)

# Конфигурация тестовой базы данных
TEST_DB_HOST = os.getenv("TEST_DB_HOST", "localhost")
TEST_DB_PORT = os.getenv("TEST_DB_PORT", "5433")
TEST_DB_USER = os.getenv("TEST_DB_USER", "postgres")
TEST_DB_PASSWORD = os.getenv("TEST_DB_PASSWORD", "postgres")
TEST_DB_NAME = os.getenv("TEST_DB_NAME", "contact_manager_test")

# URL подключения к тестовой базе данных
TEST_DATABASE_URL = (
    f"postgresql+asyncpg://{TEST_DB_USER}:{TEST_DB_PASSWORD}"
    f"@{TEST_DB_HOST}:{TEST_DB_PORT}/{TEST_DB_NAME}"
)

# Создание тестового движка
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    future=True
)

# Создание тестовой фабрики сессий
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False
)


@pytest_asyncio.fixture(scope="session")
def event_loop():
    """
    Создаёт event loop с session scope для async фикстур.
    """
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_database():
    """
    Фикстура для создания таблиц один раз для всех тестов.
    """
    async with test_engine.connect() as conn:
        await conn.run_sync(
            lambda sync_conn: Base.metadata.create_all(
                bind=sync_conn, checkfirst=True
            )
        )
        await conn.commit()
    yield


@pytest_asyncio.fixture(scope="function")
async def db_session():
    """
    Фикстура для создания тестовой сессии базы данных.
    Очищает данные между тестами через откат транзакции.
    """
    async with TestSessionLocal() as session:
        yield session
        # Откатываем все изменения в тесте
        await session.rollback()


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession):
    """
    Фикстура для создания тестового HTTP клиента.
    Заменяет зависимость get_db на тестовую сессию.
    """
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

    # Восстановление оригинальной зависимости
    app.dependency_overrides.clear()


@pytest.fixture
def faker():
    """Фикстура для генератора Faker с русской локалью"""
    return Faker("ru_RU")


@pytest.fixture
def sample_phone(faker):
    """Тестовый номер телефона, сгенерированный через Faker"""
    return faker.phone_number()


@pytest.fixture
def sample_address(faker):
    """Тестовый адрес, сгенерированный через Faker"""
    return faker.address()


@pytest.fixture
def sample_address_updated(faker):
    """Обновлённый тестовый адрес, сгенерированный через Faker"""
    return faker.address()


class PhoneAddressFactory(factory.Factory):
    """Фабрика для создания экземпляров PhoneAddress"""

    class Meta:
        model = PhoneAddress

    phone = factory.Faker("phone_number", locale="ru_RU")
    address = factory.Faker("address", locale="ru_RU")


# Регистрация фабрики для pytest-factoryboy
register(PhoneAddressFactory)


@pytest.fixture
def phone_address(phone_address_factory):
    """Фикстура для создания экземпляра PhoneAddress через фабрику"""
    return phone_address_factory.build()
