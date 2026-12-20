from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict



class VisitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    customer_id: int

    confidence: float

    visit_time: Optional[datetime] = None

    location: str
