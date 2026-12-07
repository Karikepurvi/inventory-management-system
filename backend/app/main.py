from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI

from app.modules.products import models as product_models
from app.modules.products.routes import router as product_router

from app.modules.users import models as user_models
from app.modules.users.routes import router as user_router

from app.modules.inventory import models as inventory_models

from app.modules.inventory.routes import router as inventory_router

from app.modules.orders import models as order_models

from app.modules.orders.routes import router as order_router

from app.modules.customers import models as customer_models
from app.modules.customers.routes import router as customer_router

from app.modules.suppliers import models as supplier_models
from app.modules.suppliers.routes import router as supplier_router

from app.modules.purchase_orders import models as purchase_order_models
from app.modules.purchase_orders.routes import router as purchase_order_router
from app.modules.reports.routes import router as reports_router
from app.modules.returns.models import Return, ReturnItem
from app.modules.returns.routes import router as returns_router
from app.modules.audit.models import AuditLog
from app.modules.audit.routes import router as audit_router
from app.modules.notifications.routes import router as notifications_router
from app.modules.notifications.models import Notification
app = FastAPI(
    title="Inventory Management API",
    version="1.0.0"
)

# Register product routes
app.include_router(product_router)

# Register user routes
app.include_router(user_router)

app.include_router(inventory_router)
app.include_router(order_router)
app.include_router(customer_router)
app.include_router(supplier_router)
app.include_router(purchase_order_router)
app.include_router(reports_router)
app.include_router(returns_router)
app.include_router(audit_router)
app.include_router(notifications_router)

@app.get("/")
def home():
    return {"message": "Inventory Management API is running"}
