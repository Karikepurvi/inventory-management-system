from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.modules.suppliers.models import Supplier
from app.modules.suppliers.schemas import (
    SupplierCreate,
    SupplierUpdate,
    SupplierResponse
)
from app.modules.users.routes import get_current_user, require_roles

router = APIRouter(
    prefix="/api/suppliers",
    tags=["Suppliers"]
)


# CREATE SUPPLIER
@router.post("/", response_model=SupplierResponse)
def create_supplier(
    data: SupplierCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    existing = db.query(Supplier).filter(
        Supplier.email == data.email
    ).first()

    if existing:
        raise HTTPException(400, "Supplier email already exists")

    supplier = Supplier(**data.model_dump())

    db.add(supplier)
    db.commit()
    db.refresh(supplier)

    return supplier


# GET ALL SUPPLIERS
@router.get("/", response_model=list[SupplierResponse])
def get_suppliers(
    skip: int = 0,
    limit: int = 10,
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    query = db.query(Supplier)

    if search:
        query = query.filter(
            Supplier.name.ilike(f"%{search}%")
        )

    return query.order_by(
        Supplier.id.desc()
    ).offset(skip).limit(limit).all()


# GET SUPPLIER BY ID
@router.get("/{supplier_id}", response_model=SupplierResponse)
def get_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    supplier = db.query(Supplier).filter(
        Supplier.id == supplier_id
    ).first()

    if not supplier:
        raise HTTPException(404, "Supplier not found")

    return supplier


# UPDATE SUPPLIER
@router.put("/{supplier_id}", response_model=SupplierResponse)
def update_supplier(
    supplier_id: int,
    data: SupplierUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    supplier = db.query(Supplier).filter(
        Supplier.id == supplier_id
    ).first()

    if not supplier:
        raise HTTPException(404, "Supplier not found")

    updates = data.model_dump(exclude_unset=True)

    if "email" in updates:
        existing = db.query(Supplier).filter(
            Supplier.email == updates["email"],
            Supplier.id != supplier_id
        ).first()

        if existing:
            raise HTTPException(400, "Supplier email already exists")

    for key, value in updates.items():
        setattr(supplier, key, value)

    db.commit()
    db.refresh(supplier)

    return supplier


# DELETE SUPPLIER
@router.delete("/{supplier_id}")
def delete_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    supplier = db.query(Supplier).filter(
        Supplier.id == supplier_id
    ).first()

    if not supplier:
        raise HTTPException(404, "Supplier not found")

    db.delete(supplier)
    db.commit()

    return {"message": "Supplier deleted successfully"}