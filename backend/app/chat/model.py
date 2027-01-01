from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.database.base import Base
from app.utils.helpers import current_timestamp


class Chat(Base):
    __tablename__ = "chat_logs"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(Integer, ForeignKey("customers.id"))

    store_id = Column(Integer, ForeignKey("stores.id", ondelete="SET NULL"), nullable=True, index=True)

    user_message = Column(String)

    bot_response = Column(String)

    timestamp = Column(DateTime, default=current_timestamp)

    customer = relationship(
        "Customer",
        back_populates="chats"
    )

    store = relationship("Store")
