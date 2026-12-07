from pydantic import BaseModel
from decimal import Decimal


class DashboardSummary(BaseModel):
    total_products: int
    total_customers: int
    total_suppliers: int
    total_orders: int
    total_purchase_orders: int


class InventoryValuation(BaseModel):
    total_products: int
    total_stock: int
    total_value: Decimal


class LowStockResponse(BaseModel):
    product_id: int
    product_name: str
    quantity: int