from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, String
from sqlalchemy.orm import relationship

from app.database.base import Base
from app.utils.helpers import current_timestamp


class Visit(Base):
    __tablename__ = "visits"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(Integer, ForeignKey("customers.id"))

    store_id = Column(Integer, ForeignKey("stores.id", ondelete="SET NULL"), nullable=True, index=True)

    visit_time = Column(DateTime, default=current_timestamp)

    confidence = Column(Float)

    location = Column(String)

    customer = relationship(
        "Customer",
        back_populates="visits"
    )

    store = relationship("Store")
