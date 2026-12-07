
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


# Request schema for stock-in and stock-out
class StockChangeRequest(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)
    reason: str | None = Field(default=None, max_length=255)


# Response schema for current stock
class StockLevelResponse(BaseModel):
    product_id: int
    product_name: str
    quantity: int


# Response schema for stock movement history
class StockMovementResponse(BaseModel):
    id: int
    product_id: int
    user_id: int
    movement_type: str
    quantity: int
    reason: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
