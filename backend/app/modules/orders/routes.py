
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from decimal import Decimal

from app.database.connection import get_db

from app.modules.orders.models import Order, OrderItem
from app.modules.orders.schemas import (
    OrderCreate,
    OrderResponse,
    OrderStatusUpdate
)

from app.modules.products.models import Product
from app.modules.inventory.models import StockMovement

from app.modules.users.routes import (
    get_current_user,
    require_roles
)

from app.modules.audit.service import create_audit_log
from app.modules.notifications.service import (
    notify_order_user,
    notify_admins_low_stock
)


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"]
)


# CREATE ORDER
@router.post("/", response_model=OrderResponse)
def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        total_amount = Decimal("0.00")
        order_items = []

        # Validate products and available stock
        for item in order_data.items:

            product = (
                db.query(Product)
                .filter(Product.id == item.product_id)
                .with_for_update()
                .first()
            )

            if not product:
                raise HTTPException(
                    status_code=404,
                    detail=f"Product {item.product_id} not found"
                )

            if product.quantity < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for {product.name}"
                )

            unit_price = Decimal(str(product.price))
            subtotal = unit_price * item.quantity

            total_amount += subtotal

            order_items.append({
                "product": product,
                "quantity": item.quantity,
                "unit_price": unit_price,
                "subtotal": subtotal
            })

        # Create order
        new_order = Order(
            user_id=current_user.id,
            status="PENDING",
            total_amount=total_amount
        )

        db.add(new_order)
        db.flush()

        # Create order items and update stock
        for item in order_items:

            product = item["product"]

            product.quantity -= item["quantity"]
            notify_admins_low_stock(db, product)

            new_item = OrderItem(
                order_id=new_order.id,
                product_id=product.id,
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                subtotal=item["subtotal"]
            )

            db.add(new_item)

            movement = StockMovement(
                product_id=product.id,
                user_id=current_user.id,
                movement_type="STOCK_OUT",
                quantity=item["quantity"],
                reason=f"Order #{new_order.id}"
            )

            db.add(movement)

        # Audit log
        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="CREATE",
            entity_type="Order",
            entity_id=new_order.id,
            description=f"Created order #{new_order.id} with total amount {total_amount}"
        )
        notify_order_user(
    db=db,
    user_id=current_user.id,
    order_id=new_order.id,
    title="Order Created",
    message=f"Your order #{new_order.id} has been placed successfully."
)

        db.commit()
        db.refresh(new_order)

        return new_order

    except Exception:
        db.rollback()
        raise


# GET ALL ORDERS
@router.get("/", response_model=list[OrderResponse])
def get_orders(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    query = db.query(Order)

    # Admin can view all orders
    if current_user.role != "admin":
        query = query.filter(
            Order.user_id == current_user.id
        )

    orders = query.order_by(
        Order.created_at.desc()
    ).all()

    return orders


# GET ORDER BY ID
@router.get("/{order_id}", response_model=OrderResponse)
def get_order_by_id(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    order = (
        db.query(Order)
        .filter(Order.id == order_id)
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    # Staff can only view their own orders
    if current_user.role != "admin" and order.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to view this order"
        )

    return order


# UPDATE ORDER STATUS
@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    status_data: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    try:
        # Lock order to prevent concurrent updates
        order = (
            db.query(Order)
            .filter(Order.id == order_id)
            .with_for_update()
            .first()
        )

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        old_status = order.status
        new_status = status_data.status

        # Prevent duplicate cancellation
        if old_status == "CANCELLED" and new_status == "CANCELLED":
            raise HTTPException(
                status_code=400,
                detail="Order is already cancelled"
            )

        # Restore stock when order is cancelled
        if new_status == "CANCELLED" and old_status != "CANCELLED":

            for item in order.items:

                product = (
                    db.query(Product)
                    .filter(Product.id == item.product_id)
                    .with_for_update()
                    .first()
                )

                if not product:
                    raise HTTPException(
                        status_code=404,
                        detail=f"Product {item.product_id} not found"
                    )

                product.quantity += item.quantity

                movement = StockMovement(
                    product_id=product.id,
                    user_id=current_user.id,
                    movement_type="STOCK_IN",
                    quantity=item.quantity,
                    reason=f"Order #{order.id} cancelled"
                )

                db.add(movement)

        # Update order status
        order.status = new_status
        notify_order_user(
    db=db,
    user_id=order.user_id,
    order_id=order.id,
    title="Order Status Updated",
    message=f"Your order #{order.id} status is now {new_status}."
)

        # Audit log
        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="UPDATE_STATUS",
            entity_type="Order",
            entity_id=order.id,
            description=f"Order #{order.id} status changed from {old_status} to {new_status}"
        )

        db.commit()
        db.refresh(order)

        return order

    except Exception:
        db.rollback()
        raise
