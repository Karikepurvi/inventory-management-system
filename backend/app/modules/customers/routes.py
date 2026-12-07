from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.modules.customers.models import Customer
from app.modules.customers.schemas import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse
)
from app.modules.users.routes import get_current_user, require_roles

router = APIRouter(
    prefix="/api/customers",
    tags=["Customers"]
)


# CREATE CUSTOMER
@router.post("/", response_model=CustomerResponse)
def create_customer(
    data: CustomerCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    existing = db.query(Customer).filter(
        Customer.email == data.email
    ).first()

    if existing:
        raise HTTPException(400, "Email already registered")

    customer = Customer(**data.model_dump())

    db.add(customer)
    db.commit()
    db.refresh(customer)

    return customer


# GET ALL CUSTOMERS
@router.get("/", response_model=list[CustomerResponse])
def get_customers(
    skip: int = 0,
    limit: int = 10,
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    query = db.query(Customer)

    if search:
        query = query.filter(
            Customer.name.ilike(f"%{search}%")
        )

    return query.order_by(
        Customer.id.desc()
    ).offset(skip).limit(limit).all()


# GET CUSTOMER BY ID
@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if not customer:
        raise HTTPException(404, "Customer not found")

    return customer


# UPDATE CUSTOMER
@router.put("/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: int,
    data: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if not customer:
        raise HTTPException(404, "Customer not found")

    updates = data.model_dump(exclude_unset=True)

    if "email" in updates:
        existing = db.query(Customer).filter(
            Customer.email == updates["email"],
            Customer.id != customer_id
        ).first()

        if existing:
            raise HTTPException(400, "Email already registered")

    for key, value in updates.items():
        setattr(customer, key, value)

    db.commit()
    db.refresh(customer)

    return customer


# DELETE CUSTOMER
@router.delete("/{customer_id}")
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if not customer:
        raise HTTPException(404, "Customer not found")

    db.delete(customer)
    db.commit()

    return {"message": "Customer deleted successfully"}