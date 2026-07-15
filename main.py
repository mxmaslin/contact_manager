"""
Микросервис для управления связками "телефон-адрес"

Этот сервис предоставляет REST API для хранения и управления данными о телефонах и адресах.
Данные хранятся в PostgreSQL для надёжного и структурированного хранения.

Основные возможности:
- Получение адреса по номеру телефона
- Создание новой связки телефон-адрес
- Обновление адреса для существующего телефона
- Удаление записи
"""

import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import text
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base, engine, get_db
from models import PhoneAddress

load_dotenv()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Управление жизненным циклом приложения.
    Создаёт таблицы в базе данных при запуске.
    """
    # Создание таблиц при запуске
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created/verified")

    yield

    await engine.dispose()
    logger.info("Database connections closed")


# Инициализация FastAPI приложения
app = FastAPI(
    title="Contact Manager API",
    description="Микросервис для управления связками телефон-адрес",
    version="1.0.0",
    lifespan=lifespan
)


# Модели данных Pydantic
class PhoneAddressCreate(BaseModel):
    """Модель для создания новой связки телефон-адрес"""
    phone: str = Field(..., description="Номер телефона", example="+79991234567")
    address: str = Field(..., description="Адрес", example="г. Москва, ул. Ленина, д. 1")


class AddressUpdate(BaseModel):
    """Модель для обновления адреса"""
    address: str = Field(..., description="Новый адрес", example="г. Санкт-Петербург, Невский пр., д. 28")


class PhoneAddressResponse(BaseModel):
    """Модель ответа с данными о телефоне и адресе"""
    phone: str
    address: str


@app.get("/health", tags=["health"])
async def health(db: AsyncSession = Depends(get_db)):
    """Liveness + readiness: проверка подключения к PostgreSQL."""
    await db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/")
async def root():
    """Корневой эндпоинт с информацией о сервисе"""
    return {
        "service": "Contact Manager API",
        "version": "1.0.0",
        "description": "Микросервис для управления связками телефон-адрес",
        "endpoints": {
            "GET /phone/{phone}": "Получить адрес по номеру телефона",
            "POST /phone": "Создать новую связку телефон-адрес",
            "PUT /phone/{phone}": "Обновить адрес для телефона",
            "DELETE /phone/{phone}": "Удалить запись"
        }
    }


@app.get(
    "/phone/{phone}",
    response_model=PhoneAddressResponse,
    status_code=status.HTTP_200_OK,
    summary="Получить адрес по номеру телефона",
    description="""
    Получает сохранённый адрес по номеру телефона.

    Используется для быстрой проверки наличия данных и извлечения адреса клиента.
    Данные извлекаются из PostgreSQL по номеру телефона.

    **Возвращает:**
    - HTTP 200: Адрес найден, возвращается в формате JSON
    - HTTP 404: Телефон не найден в системе
    """
)
async def get_address_by_phone(phone: str, db: AsyncSession = Depends(get_db)):
    """
    Получение адреса по номеру телефона.

    Args:
        phone: Номер телефона для поиска
        db: Сессия базы данных

    Returns:
        PhoneAddressResponse: Объект с телефоном и адресом

    Raises:
        HTTPException 404: Если телефон не найден
    """
    result = await db.execute(
        select(PhoneAddress).where(PhoneAddress.phone == phone)
    )
    phone_address = result.scalar_one_or_none()

    if phone_address is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Телефон {phone} не найден в системе"
        )

    return PhoneAddressResponse(phone=phone_address.phone, address=phone_address.address)


@app.post(
    "/phone",
    response_model=PhoneAddressResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать новую связку телефон-адрес",
    description="""
    Регистрирует новую связку телефон-адрес в системе.

    Используется при первом обращении клиента или регистрации нового пользователя.
    Сохраняет данные в PostgreSQL, используя номер телефона в качестве первичного ключа.

    **Возвращает:**
    - HTTP 201: Запись успешно создана
    - HTTP 409: Телефон уже существует в системе (конфликт)
    """
)
async def create_phone_address(
    data: PhoneAddressCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Создание новой связки телефон-адрес.

    Args:
        data: Данные с телефоном и адресом
        db: Сессия базы данных

    Returns:
        PhoneAddressResponse: Созданная запись

    Raises:
        HTTPException 409: Если телефон уже существует
    """
    # Проверка существования записи
    result = await db.execute(
        select(PhoneAddress).where(PhoneAddress.phone == data.phone)
    )
    existing = result.scalar_one_or_none()

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Телефон {data.phone} уже существует в системе. Используйте PUT для обновления."
        )

    # Создание новой записи
    new_phone_address = PhoneAddress(phone=data.phone, address=data.address)
    db.add(new_phone_address)
    await db.commit()
    await db.refresh(new_phone_address)

    return PhoneAddressResponse(phone=new_phone_address.phone, address=new_phone_address.address)


@app.put(
    "/phone/{phone}",
    response_model=PhoneAddressResponse,
    status_code=status.HTTP_200_OK,
    summary="Обновить адрес для телефона",
    description="""
    Актуализирует адрес клиента.

    Используется когда клиент переехал или изменил адрес доставки.
    Обновляет адрес для указанного номера телефона в PostgreSQL.

    **Возвращает:**
    - HTTP 200: Адрес успешно обновлён
    - HTTP 404: Телефон не найден в системе
    """
)
async def update_phone_address(
    phone: str,
    data: AddressUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Обновление адреса для существующего телефона.

    Args:
        phone: Номер телефона для обновления
        data: Новый адрес
        db: Сессия базы данных

    Returns:
        PhoneAddressResponse: Обновлённая запись

    Raises:
        HTTPException 404: Если телефон не найден
    """
    # Поиск записи
    result = await db.execute(
        select(PhoneAddress).where(PhoneAddress.phone == phone)
    )
    phone_address = result.scalar_one_or_none()

    if phone_address is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Телефон {phone} не найден в системе. Используйте POST для создания."
        )

    # Обновление адреса
    phone_address.address = data.address
    await db.commit()
    await db.refresh(phone_address)

    return PhoneAddressResponse(phone=phone_address.phone, address=phone_address.address)


@app.delete(
    "/phone/{phone}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить запись",
    description="""
    Удаляет устаревшие или ошибочные данные из системы.

    Удаляет запись из PostgreSQL по номеру телефона.

    **Возвращает:**
    - HTTP 204: Запись успешно удалена (без содержимого)
    - HTTP 404: Запись не найдена
    """
)
async def delete_phone_address(phone: str, db: AsyncSession = Depends(get_db)):
    """
    Удаление записи по номеру телефона.

    Args:
        phone: Номер телефона для удаления
        db: Сессия базы данных

    Raises:
        HTTPException 404: Если запись не найдена
    """
    # Поиск записи
    result = await db.execute(
        select(PhoneAddress).where(PhoneAddress.phone == phone)
    )
    phone_address = result.scalar_one_or_none()

    if phone_address is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Телефон {phone} не найден в системе"
        )

    # Удаление записи
    await db.delete(phone_address)
    await db.commit()

    # Очистка кэша сессии после удаления для корректной работы в тестах
    db.expire_all()

    # HTTP 204 не возвращает тело ответа
    return None
