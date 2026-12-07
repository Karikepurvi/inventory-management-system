
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.connection import get_db
from app.modules.users.routes import get_current_user, require_roles

from app.modules.products.models import Product
from app.modules.customers.models import Customer
from app.modules.suppliers.models import Supplier
from app.modules.orders.models import Order
from app.modules.purchase_orders.models import PurchaseOrder

router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"]
)

admin_only = Depends(require_roles("admin"))


# 1. Dashboard Summary
@router.get("/dashboard")
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
    _: None = admin_only
):
    return {
        "total_products": db.query(func.count(Product.id)).scalar(),
        "total_customers": db.query(func.count(Customer.id)).scalar(),
        "total_suppliers": db.query(func.count(Supplier.id)).scalar(),
        "total_orders": db.query(func.count(Order.id)).scalar(),
        "total_purchase_orders": db.query(
            func.count(PurchaseOrder.id)
        ).scalar()
    }


# 2. Inventory Valuation
@router.get("/inventory-valuation")
def inventory_valuation(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
    _: None = admin_only
):
    total_products = db.query(func.count(Product.id)).scalar() or 0
    total_stock = db.query(
        func.coalesce(func.sum(Product.quantity), 0)
    ).scalar()

    total_value = db.query(
        func.coalesce(
            func.sum(Product.quantity * Product.price), 0
        )
    ).scalar()

    return {
        "total_products": total_products,
        "total_stock": total_stock,
        "total_value": Decimal(str(total_value))
    }


# 3. Low Stock Report
@router.get("/low-stock")
def low_stock_report(
    threshold: int = Query(default=5, ge=0),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
    _: None = admin_only
):
    products = db.query(Product).filter(
        Product.quantity <= threshold
    ).all()

    return [
        {
            "product_id": product.id,
            "product_name": product.name,
            "quantity": product.quantity
        }
        for product in products
    ]


# Helper: apply inclusive date range
def apply_date_filter(query, model, start_date, end_date):
    if start_date:
        start = datetime.combine(start_date, time.min)
        query = query.filter(model.created_at >= start)

    if end_date:
        end_exclusive = datetime.combine(
            end_date + timedelta(days=1), time.min
        )
        query = query.filter(model.created_at < end_exclusive)

    return query


# 4. Sales Report
@router.get("/sales")
def sales_report(
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
    _: None = admin_only
):
    query = db.query(Order).filter(
        Order.status.in_(["CONFIRMED", "SHIPPED", "DELIVERED"])
    )

    query = apply_date_filter(
        query, Order, start_date, end_date
    )

    orders = query.all()

    return {
        "total_orders": len(orders),
        "total_sales": sum(
            (order.total_amount for order in orders),
            Decimal("0.00")
        )
    }


# 5. Purchase Report
@router.get("/purchases")
def purchase_report(
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
    _: None = admin_only
):
    query = db.query(PurchaseOrder).filter(
        PurchaseOrder.status != "CANCELLED"
    )

    query = apply_date_filter(
        query, PurchaseOrder, start_date, end_date
    )

    purchase_orders = query.all()

    return {
        "total_purchase_orders": len(purchase_orders),
        "total_purchase_amount": sum(
            (po.total_amount for po in purchase_orders),
            Decimal("0.00")
        )
    }
