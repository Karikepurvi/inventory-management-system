from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database.connection import get_db
from app.modules.products.models import Product
from app.modules.products.schemas import ProductCreate, ProductResponse
from app.modules.audit.service import create_audit_log
from app.modules.users.routes import get_current_user
from app.modules.audit.service import create_audit_log

router = APIRouter(prefix="/api/products", tags=["Products"])



# CREATE PRODUCT
@router.post("/", response_model=ProductResponse, status_code=201)
def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    product = Product(**data.model_dump())

    db.add(product)

    try:
        db.flush()

        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="CREATE",
            entity_type="Product",
            entity_id=product.id,
            description=f"Created product: {product.name}"
        )

        db.commit()
        db.refresh(product)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Product SKU already exists"
        )

    except Exception:
        db.rollback()
        raise

    return product



# GET ALL PRODUCTS
@router.get("/", response_model=list[ProductResponse])
def get_products(
    skip: int = 0,
    limit: int = Query(default=10, ge=1, le=100),
    search: str | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(Product)

    if search:
        query = query.filter(
            Product.name.ilike(f"%{search}%")
        )

    return query.offset(skip).limit(limit).all()


# GET PRODUCT BY ID
@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


# UPDATE PRODUCT
@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    data: ProductCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    for key, value in data.model_dump().items():
        setattr(product, key, value)

    try:
        db.flush()

        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="UPDATE",
            entity_type="Product",
            entity_id=product.id,
            description=f"Updated product: {product.name}"
        )

        db.commit()
        db.refresh(product)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Product SKU already exists"
        )

    except Exception:
        db.rollback()
        raise

    return product



# DELETE PRODUCT
@router.delete("/{product_id}", status_code=204)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    try:
        product_name = product.name
        product_id_value = product.id

        create_audit_log(
            db=db,
            user_id=current_user.id,
            action="DELETE",
            entity_type="Product",
            entity_id=product_id_value,
            description=f"Deleted product: {product_name}"
        )

        db.delete(product)
        db.commit()

    except Exception:
        db.rollback()
        raise