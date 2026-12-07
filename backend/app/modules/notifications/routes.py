
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.modules.users.routes import (
    get_current_user,
    require_roles
)
from app.modules.notifications.models import Notification
from app.modules.notifications.schemas import NotificationResponse
from app.modules.notifications.service import (
    notify_admins_low_stock
)
from app.modules.products.models import Product


router = APIRouter(
    prefix="/api/notifications",
    tags=["Notifications"]
)


# VIEW MY NOTIFICATIONS
@router.get("/", response_model=list[NotificationResponse])
def get_notifications(
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


# GET UNREAD NOTIFICATION COUNT
@router.get("/unread-count")
def get_unread_count(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    count = db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).count()

    return {"unread_count": count}


# MARK ONE NOTIFICATION AS READ
@router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    notification.is_read = True
    db.commit()

    return {"message": "Notification marked as read"}


# MARK ALL NOTIFICATIONS AS READ
@router.patch("/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).update(
        {"is_read": True},
        synchronize_session=False
    )

    db.commit()

    return {"message": "All notifications marked as read"}


# CHECK LOW STOCK AND GENERATE ALERTS
@router.post("/check-low-stock")
def check_low_stock(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    try:
        products = db.query(Product).filter(
            Product.quantity <= 5
        ).all()

        for product in products:
            notify_admins_low_stock(db, product)

        db.commit()

        return {
            "message": "Low-stock check completed",
            "products_checked": len(products)
        }

    except Exception:
        db.rollback()
        raise
