
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.connection import get_db
from app.modules.users.routes import get_current_user, require_roles

from app.modules.orders.models import Order
from app.modules.products.models import Product
from app.modules.inventory.models import StockMovement

from app.modules.returns.models import Return, ReturnItem
from app.modules.returns.schemas import (
    ReturnCreate,
    ReturnResponse,
    ReturnStatusUpdate
)

from app.modules.audit.service import create_audit_log


router = APIRouter(
    prefix="/api/returns",
    tags=["Returns"]
)


# 1. CUSTOMER CREATES A RETURN REQUEST
@router.post("/", response_model=ReturnResponse)
def create_return(
    return_data: ReturnCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        # Lock the order while validating return quantities
        order = (
            db.query(Order)
            .filter(Order.id == return_data.order_id)
            .with_for_update()
            .first()
        )

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can only return your own orders"
            )

        if order.status == "CANCELLED":
            raise HTTPException(
                status_code=400,
                detail="Cancelled orders cannot be returned"
            )

        # Combine quantities if the same product appears more than once
        requested_quantities = defaultdict(int)

        for item in return_data.items:
            requested_quantities[item.product_id] += item.quantity

        order_items = {
            item.product_id: item.quantity
            for item in order.items
        }

        for product_id, requested_quantity in requested_quantities.items():

            original_quantity = order_items.get(product_id)

            if original_quantity is None:
                raise HTTPException(
                    status_code=400,
                    detail=f"Product {product_id} is not part of this order"
                )

            already_returned = (
                db.query(
                    func.coalesce(func.sum(ReturnItem.quantity), 0)
                )
                .join(Return, Return.id == ReturnItem.return_id)
                .filter(
                    Return.order_id == order.id,
                    Return.status.in_(("PENDING", "APPROVED")),
                    ReturnItem.product_id == product_id
                )
                .scalar()
            )

            remaining_quantity = original_quantity - already_returned

            if requested_quantity > remaining_quantity:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Only {remaining_quantity} units of "
                        f"product {product_id} can still be returned"
                    )
                )

        # Create return request
        new_return = Return(
            order_id=order.id,
            user_id=current_user.id,
            reason=return_data.reason,
            status="PENDING"
        )

        db.add(new_return)
        db.flush()

        for product_id, quantity in requested_quantities.items():
            db.add(
                ReturnItem(
                    return_id=new_return.id,
                    product_id=product_id,
                    quantity=quantity
                )
            )

        # Audit log
        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="CREATE",
            entity_type="Return",
            entity_id=new_return.id,
            description=f"Created return request #{new_return.id} for order #{order.id}"
        )

        db.commit()
        db.refresh(new_return)

        return new_return

    except Exception:
        db.rollback()
        raise


# 2. VIEW ALL RETURN REQUESTS
@router.get("/", response_model=list[ReturnResponse])
def get_returns(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    query = db.query(Return)

    if current_user.role != "admin":
        query = query.filter(Return.user_id == current_user.id)

    return query.order_by(Return.created_at.desc()).all()


# 3. VIEW ONE RETURN REQUEST
@router.get("/{return_id}", response_model=ReturnResponse)
def get_return(
    return_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return_request = (
        db.query(Return)
        .filter(Return.id == return_id)
        .first()
    )

    if not return_request:
        raise HTTPException(
            status_code=404,
            detail="Return request not found"
        )

    if (
        current_user.role != "admin"
        and return_request.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot view this return request"
        )

    return return_request


# 4. ADMIN APPROVES OR REJECTS A RETURN
@router.patch("/{return_id}/status", response_model=ReturnResponse)
def update_return_status(
    return_id: int,
    status_data: ReturnStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    try:
        return_request = (
            db.query(Return)
            .filter(Return.id == return_id)
            .with_for_update()
            .first()
        )

        if not return_request:
            raise HTTPException(
                status_code=404,
                detail="Return request not found"
            )

        if return_request.status != "PENDING":
            raise HTTPException(
                status_code=400,
                detail="This return request has already been processed"
            )

        new_status = status_data.status

        if new_status == "APPROVED":

            order = (
                db.query(Order)
                .filter(Order.id == return_request.order_id)
                .with_for_update()
                .first()
            )

            if not order or order.status == "CANCELLED":
                raise HTTPException(
                    status_code=400,
                    detail="Cannot approve return for a cancelled or missing order"
                )

            for item in return_request.items:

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

                # Restore returned quantity
                product.quantity += item.quantity

                # Record stock movement
                movement = StockMovement(
                    product_id=product.id,
                    user_id=current_user.id,
                    movement_type="STOCK_IN",
                    quantity=item.quantity,
                    reason=f"Customer return #{return_request.id} approved"
                )

                db.add(movement)

        # Update return status
        return_request.status = new_status

        # Audit log for approval or rejection
        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="APPROVE" if new_status == "APPROVED" else "REJECT",
            entity_type="Return",
            entity_id=return_request.id,
            description=(
                f"Return request #{return_request.id} "
                f"for order #{return_request.order_id} "
                f"was {new_status.lower()}"
            )
        )

        db.commit()
        db.refresh(return_request)

        return return_request

    except Exception:
        db.rollback()
        raise
