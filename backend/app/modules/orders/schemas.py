
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from decimal import Decimal


# CREATE ORDER ITEM
class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


# CREATE ORDER
class OrderCreate(BaseModel):
    items: list[OrderItemCreate] = Field(min_length=1)


# ORDER ITEM RESPONSE
class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    model_config = ConfigDict(from_attributes=True)


# ORDER RESPONSE
class OrderResponse(BaseModel):
    id: int
    user_id: int
    status: str
    total_amount: Decimal
    created_at: datetime
    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)

class OrderStatusUpdate(BaseModel):
    status: str = Field(
        pattern="^(PENDING|CONFIRMED|SHIPPED|DELIVERED|CANCELLED)$"
    )
