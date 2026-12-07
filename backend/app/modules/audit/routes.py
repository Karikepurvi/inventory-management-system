
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.modules.users.routes import require_roles
from app.modules.audit.service import create_audit_log
from fastapi import Query
from app.modules.audit.models import AuditLog
from app.modules.audit.schemas import AuditLogResponse

router = APIRouter(
    prefix="/api/audit",
    tags=["Audit Logs"]
)


@router.post("/test")
def test_audit_log(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="TEST",
        entity_type="System",
        description="Testing audit logging"
    )

    db.commit()

    return {"message": "Audit log created successfully"}

@router.get("/", response_model=list[AuditLogResponse])
def get_audit_logs(
    user_id: int | None = None,
    action: str | None = None,
    entity_type: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    query = db.query(AuditLog)

    if user_id is not None:
        query = query.filter(AuditLog.user_id == user_id)

    if action:
        query = query.filter(
            AuditLog.action.ilike(action)
        )

    if entity_type:
        query = query.filter(
            AuditLog.entity_type.ilike(entity_type)
        )

    logs = (
        query
        .order_by(AuditLog.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return logs
