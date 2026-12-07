
from sqlalchemy.orm import Session

from app.modules.notifications.models import Notification
from app.modules.users.models import User
from app.modules.products.models import Product


LOW_STOCK_THRESHOLD = 5


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    notification_type: str,
    entity_type: str | None = None,
    entity_id: int | None = None
):
    notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        entity_type=entity_type,
        entity_id=entity_id
    )

    db.add(notification)
    return notification


def notify_admins_low_stock(
    db: Session,
    product: Product
):
    if product.quantity > LOW_STOCK_THRESHOLD:
        return

    admins = db.query(User).filter(
        User.role == "admin"
    ).all()

    for admin in admins:

        # Avoid repeated unread alerts for the same product
        existing = db.query(Notification).filter(
            Notification.user_id == admin.id,
            Notification.notification_type == "LOW_STOCK",
            Notification.entity_type == "Product",
            Notification.entity_id == product.id,
            Notification.is_read == False
        ).first()

        if existing:
            existing.message = (
                f"{product.name} has only "
                f"{product.quantity} units remaining."
            )
            continue

        create_notification(
            db=db,
            user_id=admin.id,
            title="Low Stock Alert",
            message=(
                f"{product.name} is running low. "
                f"Only {product.quantity} units remaining."
            ),
            notification_type="LOW_STOCK",
            entity_type="Product",
            entity_id=product.id
        )


def notify_order_user(
    db: Session,
    user_id: int,
    order_id: int,
    message: str,
    title: str = "Order Update"
):
    create_notification(
        db=db,
        user_id=user_id,
        title=title,
        message=message,
        notification_type="ORDER",
        entity_type="Order",
        entity_id=order_id
    )
