from pydantic import BaseModel, ConfigDict


class ReviewCreate(BaseModel):
    review: str
    rating: int 


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    review: str
    rating: int
    sentiment: str | None
