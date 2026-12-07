from pydantic import BaseModel, Field, ConfigDict, EmailStr
from datetime import datetime


class CustomerCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str | None = None
    address: str | None = None


class CustomerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    phone: str | None = None
    address: str | None = None


class CustomerResponse(BaseModel):
    id: int
    name: str
    email: str
    phone: str | None
    address: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)