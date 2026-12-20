from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import relationship

from app.database.base import Base
from app.utils.helpers import current_timestamp


class User(Base):
    __tablename__ = "users"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    email = Column(
        String,
        unique=True,
        nullable=False,
        index=True,
    )

    password_hash = Column(
        String,
        nullable=False,
    )

    role = Column(
        String,
        nullable=False,
        default="CUSTOMER",
    )

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=True,
        unique=True,
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_at = Column(
        DateTime,
        default=current_timestamp,
        nullable=False,
    )

    customer = relationship(
        "Customer",
        back_populates="user",
    )
