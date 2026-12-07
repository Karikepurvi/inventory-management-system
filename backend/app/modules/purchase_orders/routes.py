
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from decimal import Decimal

from app.database.connection import get_db

from app.modules.inventory.models import StockMovement

from app.modules.purchase_orders.models import (
    PurchaseOrder,
    PurchaseOrderItem
)

from app.modules.purchase_orders.schemas import (
    PurchaseOrderCreate,
    PurchaseOrderResponse,
    PurchaseOrderStatusUpdate
)

from app.modules.suppliers.models import Supplier
from app.modules.products.models import Product

from app.modules.users.routes import (
    get_current_user,
    require_roles
)

from app.modules.audit.service import create_audit_log


router = APIRouter(
    prefix="/api/purchase-orders",
    tags=["Purchase Orders"]
)


# CREATE PURCHASE ORDER
@router.post("/", response_model=PurchaseOrderResponse)
def create_purchase_order(
    data: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    try:
        supplier = db.query(Supplier).filter(
            Supplier.id == data.supplier_id
        ).first()

        if not supplier:
            raise HTTPException(404, "Supplier not found")

        total = Decimal("0.00")
        items = []

        for item in data.items:
            product = db.query(Product).filter(
                Product.id == item.product_id
            ).first()

            if not product:
                raise HTTPException(
                    404,
                    f"Product {item.product_id} not found"
                )

            subtotal = item.unit_price * item.quantity
            total += subtotal

            items.append({
                "product_id": product.id,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "subtotal": subtotal
            })

        purchase_order = PurchaseOrder(
            supplier_id=data.supplier_id,
            user_id=current_user.id,
            status="PENDING",
            total_amount=total
        )

        db.add(purchase_order)
        db.flush()

        for item in items:
            db.add(
                PurchaseOrderItem(
                    purchase_order_id=purchase_order.id,
                    **item
                )
            )

        # Audit log
        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="CREATE",
            entity_type="PurchaseOrder",
            entity_id=purchase_order.id,
            description=(
                f"Created purchase order #{purchase_order.id} "
                f"for supplier #{data.supplier_id}. Total: {total}"
            )
        )

        db.commit()
        db.refresh(purchase_order)

        return purchase_order

    except Exception:
        db.rollback()
        raise


# GET ALL PURCHASE ORDERS
@router.get("/", response_model=list[PurchaseOrderResponse])
def get_purchase_orders(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    return db.query(PurchaseOrder).order_by(
        PurchaseOrder.created_at.desc()
    ).all()


# GET PURCHASE ORDER BY ID
@router.get("/{order_id}", response_model=PurchaseOrderResponse)
def get_purchase_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    order = db.query(PurchaseOrder).filter(
        PurchaseOrder.id == order_id
    ).first()

    if not order:
        raise HTTPException(404, "Purchase order not found")

    return order


# UPDATE PURCHASE ORDER STATUS
@router.patch(
    "/{order_id}/status",
    response_model=PurchaseOrderResponse
)
def update_purchase_order_status(
    order_id: int,
    data: PurchaseOrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    try:
        order = (
            db.query(PurchaseOrder)
            .filter(PurchaseOrder.id == order_id)
            .with_for_update()
            .first()
        )

        if not order:
            raise HTTPException(404, "Purchase order not found")

        if order.status != "PENDING":
            raise HTTPException(
                400,
                "Only pending purchase orders can be updated"
            )

        if data.status not in ["APPROVED", "CANCELLED"]:
            raise HTTPException(
                400,
                "Pending orders can only be approved or cancelled"
            )

        old_status = order.status
        order.status = data.status

        # Audit log
        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="APPROVE" if data.status == "APPROVED" else "CANCEL",
            entity_type="PurchaseOrder",
            entity_id=order.id,
            description=(
                f"Purchase order #{order.id} status changed "
                f"from {old_status} to {data.status}"
            )
        )

        db.commit()
        db.refresh(order)

        return order

    except Exception:
        db.rollback()
        raise


# RECEIVE GOODS
@router.post(
    "/{order_id}/receive",
    response_model=PurchaseOrderResponse
)
def receive_goods(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    try:
        order = (
            db.query(PurchaseOrder)
            .filter(PurchaseOrder.id == order_id)
            .with_for_update()
            .first()
        )

        if not order:
            raise HTTPException(404, "Purchase order not found")

        if order.status != "APPROVED":
            raise HTTPException(
                400,
                "Only approved purchase orders can be received"
            )

        for item in order.items:
            product = (
                db.query(Product)
                .filter(Product.id == item.product_id)
                .with_for_update()
                .first()
            )

            if not product:
                raise HTTPException(
                    404,
                    f"Product {item.product_id} not found"
                )

            product.quantity += item.quantity

            db.add(
                StockMovement(
                    product_id=product.id,
                    user_id=current_user.id,
                    movement_type="STOCK_IN",
                    quantity=item.quantity,
                    reason=f"Purchase Order #{order.id}"
                )
            )

        order.status = "RECEIVED"

        # Audit log
        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="RECEIVE",
            entity_type="PurchaseOrder",
            entity_id=order.id,
            description=(
                f"Received goods for purchase order #{order.id}. "
                f"Inventory quantities updated."
            )
        )

        db.commit()
        db.refresh(order)

        return order

    except Exception:
        db.rollback()
        raise
