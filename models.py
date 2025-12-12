"""
Модели базы данных для Contact Manager
"""

from sqlalchemy import String, Column
from database import Base


class PhoneAddress(Base):
    """Модель для хранения связок телефон-адрес"""
    __tablename__ = "phone_addresses"

    phone = Column(String, primary_key=True, index=True, nullable=False)
    address = Column(String, nullable=False)

    def __repr__(self):
        return f"<PhoneAddress(phone='{self.phone}', address='{self.address}')>"
