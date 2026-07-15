"""
Тесты для Contact Manager API

Покрывают все эндпоинты:
- GET /phone/{phone} - получение адреса
- POST /phone - создание записи
- PUT /phone/{phone} - обновление адреса
- DELETE /phone/{phone} - удаление записи
"""

from fastapi import status
from httpx import AsyncClient

from conftest import PhoneAddressFactory


class TestGetAddress:
    """Тесты для эндпоинта GET /phone/{phone}"""

    async def test_get_address_success(
        self, client: AsyncClient, db_session, sample_phone, sample_address
    ):
        """Тест успешного получения адреса"""
        # Подготовка: создаём запись в базе данных
        phone_address = PhoneAddressFactory(
            phone=sample_phone, address=sample_address
        )
        db_session.add(phone_address)
        await db_session.commit()

        # Выполнение запроса
        response = await client.get(f"/phone/{phone_address.phone}")

        # Проверка результата
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["phone"] == phone_address.phone
        assert data["address"] == phone_address.address

    async def test_get_address_not_found(self, client: AsyncClient, sample_phone, sample_address):
        """Тест получения адреса для несуществующего телефона"""
        phone_address = PhoneAddressFactory(
            phone=sample_phone, address=sample_address
        )
        response = await client.get(f"/phone/{phone_address.phone}")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "не найден" in response.json()["detail"]


class TestCreatePhoneAddress:
    """Тесты для эндпоинта POST /phone"""

    async def test_create_phone_address_success(
        self, client: AsyncClient, db_session, sample_phone, sample_address
    ):
        """Тест успешного создания новой записи"""
        # Выполнение запроса
        response = await client.post(
            "/phone",
            json={"phone": sample_phone, "address": sample_address}
        )

        # Проверка результата
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["phone"] == sample_phone
        assert data["address"] == sample_address

        # Проверка, что данные сохранились в базе данных
        from sqlalchemy import select

        from models import PhoneAddress
        result = await db_session.execute(
            select(PhoneAddress).where(PhoneAddress.phone == sample_phone, PhoneAddress.address == sample_address)
        )
        saved_record = result.scalar_one()
        assert saved_record.address == sample_address

    async def test_create_phone_address_conflict(
        self, client: AsyncClient, db_session, phone_address_factory
    ):
        """Тест создания записи для существующего телефона (конфликт)"""
        # Подготовка: создаём запись в базе данных
        phone_address = phone_address_factory.build()
        db_session.add(phone_address)
        await db_session.commit()

        # Выполнение запроса
        new_address = phone_address_factory.build().address
        response = await client.post(
            "/phone",
            json={"phone": phone_address.phone, "address": new_address}
        )

        # Проверка результата
        assert response.status_code == status.HTTP_409_CONFLICT
        assert "уже существует" in response.json()["detail"]

        # Проверка, что оригинальный адрес не изменился
        from sqlalchemy import select

        from models import PhoneAddress
        result = await db_session.execute(
            select(PhoneAddress).where(PhoneAddress.phone == phone_address.phone)
        )
        saved_record = result.scalar_one()
        assert saved_record.address == phone_address.address

    async def test_create_phone_address_invalid_data(self, client: AsyncClient):
        """Тест создания записи с невалидными данными"""
        # Отсутствует поле address
        response = await client.post(
            "/phone",
            json={"phone": "+79991234567"}
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

        # Отсутствует поле phone
        response = await client.post(
            "/phone",
            json={"address": "адрес"}
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestUpdatePhoneAddress:
    """Тесты для эндпоинта PUT /phone/{phone}"""

    async def test_update_phone_address_success(
        self, client: AsyncClient, db_session, phone_address_factory
    ):
        """Тест успешного обновления адреса"""
        # Подготовка: создаём запись в базе данных
        phone_address = phone_address_factory.build()
        db_session.add(phone_address)
        await db_session.commit()

        # Выполнение запроса
        updated_address = phone_address_factory.build().address
        response = await client.put(
            f"/phone/{phone_address.phone}",
            json={"address": updated_address}
        )

        # Проверка результата
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["phone"] == phone_address.phone
        assert data["address"] == updated_address

        # Проверка, что данные обновились в базе данных
        from sqlalchemy import select

        from models import PhoneAddress
        result = await db_session.execute(
            select(PhoneAddress).where(PhoneAddress.phone == phone_address.phone)
        )
        saved_record = result.scalar_one()
        assert saved_record.address == updated_address

    async def test_update_phone_address_not_found(
        self, client: AsyncClient, phone_address_factory
    ):
        """Тест обновления адреса для несуществующего телефона"""
        phone_address = phone_address_factory.build()
        updated_address = phone_address_factory.build().address
        response = await client.put(
            f"/phone/{phone_address.phone}",
            json={"address": updated_address}
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "не найден" in response.json()["detail"]

    async def test_update_phone_address_invalid_data(
        self, client: AsyncClient, phone_address_factory
    ):
        """Тест обновления с невалидными данными"""
        phone_address = phone_address_factory.build()
        response = await client.put(
            f"/phone/{phone_address.phone}",
            json={}
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestDeletePhoneAddress:
    """Тесты для эндпоинта DELETE /phone/{phone}"""

    async def test_delete_phone_address_success(
        self, client: AsyncClient, db_session, phone_address_factory
    ):
        """Тест успешного удаления записи"""
        # Подготовка: создаём запись в базе данных
        phone_address = phone_address_factory.build()
        db_session.add(phone_address)
        await db_session.commit()

        # Выполнение запроса
        response = await client.delete(f"/phone/{phone_address.phone}")

        # Проверка результата
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert response.content == b""  # HTTP 204 не возвращает тело

        # Очистка кэша сессии для получения свежих данных из БД
        db_session.expire_all()

        # Проверка, что запись удалена из базы данных
        from sqlalchemy import select

        from models import PhoneAddress
        result = await db_session.execute(
            select(PhoneAddress).where(PhoneAddress.phone == phone_address.phone)
        )
        saved_record = result.scalar_one_or_none()
        assert saved_record is None

    async def test_delete_phone_address_not_found(
        self, client: AsyncClient, phone_address_factory
    ):
        """Тест удаления несуществующей записи"""
        phone_address = phone_address_factory.build()
        response = await client.delete(f"/phone/{phone_address.phone}")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "не найден" in response.json()["detail"]


class TestIntegration:
    """Интеграционные тесты - полный цикл работы с данными"""

    async def test_full_lifecycle(
        self, client: AsyncClient, db_session, phone_address_factory
    ):
        """Тест полного жизненного цикла записи: создание -> чтение -> обновление -> удаление"""
        phone_address = phone_address_factory.build()
        updated_address = phone_address_factory.build().address

        # 1. Создание записи
        response = await client.post(
            "/phone",
            json={"phone": phone_address.phone, "address": phone_address.address}
        )
        assert response.status_code == status.HTTP_201_CREATED

        # 2. Чтение записи
        response = await client.get(f"/phone/{phone_address.phone}")
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["address"] == phone_address.address

        # 3. Обновление записи
        response = await client.put(
            f"/phone/{phone_address.phone}",
            json={"address": updated_address}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["address"] == updated_address

        # 4. Проверка обновления
        response = await client.get(f"/phone/{phone_address.phone}")
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["address"] == updated_address

        # 5. Удаление записи
        response = await client.delete(f"/phone/{phone_address.phone}")
        assert response.status_code == status.HTTP_204_NO_CONTENT

        # 6. Проверка удаления
        response = await client.get(f"/phone/{phone_address.phone}")
        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_multiple_phones(
        self, client: AsyncClient, db_session, phone_address_factory
    ):
        """Тест работы с несколькими телефонами"""
        # Создание нескольких записей через фабрику
        phone_addresses = [phone_address_factory.build() for _ in range(3)]

        # Создание нескольких записей
        for phone_address in phone_addresses:
            response = await client.post(
                "/phone",
                json={"phone": phone_address.phone, "address": phone_address.address}
            )
            assert response.status_code == status.HTTP_201_CREATED

        # Проверка всех записей
        for phone_address in phone_addresses:
            response = await client.get(f"/phone/{phone_address.phone}")
            assert response.status_code == status.HTTP_200_OK
            assert response.json()["address"] == phone_address.address


class TestRootEndpoint:
    """Тесты для корневого эндпоинта"""

    async def test_root_endpoint(self, client: AsyncClient):
        """Тест корневого эндпоинта"""
        response = await client.get("/")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "service" in data
        assert "version" in data
        assert "endpoints" in data


class TestHealthEndpoint:
    """Тесты для эндпоинта GET /health"""

    async def test_health_ok(self, client: AsyncClient):
        response = await client.get("/health")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"status": "ok"}
