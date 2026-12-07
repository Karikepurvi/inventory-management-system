
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class ReturnItemCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class ReturnCreate(BaseModel):
    order_id: int = Field(gt=0)
    reason: str | None = Field(default=None, max_length=255)
    items: list[ReturnItemCreate] = Field(min_length=1)


class ReturnItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int

    model_config = ConfigDict(from_attributes=True)


class ReturnResponse(BaseModel):
    id: int
    order_id: int
    user_id: int
    status: str
    reason: str | None
    created_at: datetime
    items: list[ReturnItemResponse]

    model_config = ConfigDict(from_attributes=True)


class ReturnStatusUpdate(BaseModel):
    status: str = Field(
        pattern="^(APPROVED|REJECTED)$"
    )
