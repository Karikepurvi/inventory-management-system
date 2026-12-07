
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.modules.products.models import Product
from app.modules.inventory.models import StockMovement
from app.modules.inventory.schemas import (
    StockChangeRequest,
    StockLevelResponse,
    StockMovementResponse
)
from app.modules.users.models import User
from app.modules.users.routes import get_current_user, require_roles
from app.modules.audit.service import create_audit_log
from app.modules.notifications.service import notify_admins_low_stock


router = APIRouter(
    prefix="/api/inventory",
    tags=["Inventory"]
)


# STOCK IN - ADD STOCK
@router.post("/stock-in")
def stock_in(
    data: StockChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin"))
):
    try:
        product = (
            db.query(Product)
            .filter(Product.id == data.product_id)
            .with_for_update()
            .first()
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        product.quantity += data.quantity

        movement = StockMovement(
            product_id=product.id,
            user_id=current_user.id,
            movement_type="STOCK_IN",
            quantity=data.quantity,
            reason=data.reason
        )

        db.add(movement)

        # Audit log
        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="STOCK_IN",
            entity_type="Inventory",
            entity_id=product.id,
            description=(
                f"Added {data.quantity} units to product "
                f"{product.name}. Reason: {data.reason}"
            )
        )

        db.commit()
        db.refresh(product)

        return {
            "message": "Stock added successfully",
            "product_id": product.id,
            "product_name": product.name,
            "current_stock": product.quantity
        }

    except Exception:
        db.rollback()
        raise


# STOCK OUT - REMOVE STOCK
@router.post("/stock-out")
def stock_out(
    data: StockChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin"))
):
    try:
        product = (
            db.query(Product)
            .filter(Product.id == data.product_id)
            .with_for_update()
            .first()
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        if product.quantity < data.quantity:
            raise HTTPException(
                status_code=400,
                detail="Insufficient stock available"
            )

        product.quantity -= data.quantity
        notify_admins_low_stock(db, product)

        movement = StockMovement(
            product_id=product.id,
            user_id=current_user.id,
            movement_type="STOCK_OUT",
            quantity=data.quantity,
            reason=data.reason
        )

        db.add(movement)

        # Audit log
        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="STOCK_OUT",
            entity_type="Inventory",
            entity_id=product.id,
            description=(
                f"Removed {data.quantity} units from product "
                f"{product.name}. Reason: {data.reason}"
            )
        )

        db.commit()
        db.refresh(product)

        return {
            "message": "Stock removed successfully",
            "product_id": product.id,
            "product_name": product.name,
            "current_stock": product.quantity
        }

    except Exception:
        db.rollback()
        raise


# CHECK CURRENT STOCK
@router.get("/stock/{product_id}", response_model=StockLevelResponse)
def get_stock(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return {
        "product_id": product.id,
        "product_name": product.name,
        "quantity": product.quantity
    }


# VIEW STOCK MOVEMENT HISTORY
@router.get("/movements", response_model=list[StockMovementResponse])
def get_stock_movements(
    skip: int = 0,
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return (
        db.query(StockMovement)
        .order_by(StockMovement.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
