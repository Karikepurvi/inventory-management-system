import os
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.engine import make_url
from fastapi.testclient import TestClient

# Import application first so all model modules are registered
from app.main import app

from app.database.connection import Base, get_db
from app.modules.users.models import User


# Separate test database
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://inventory_user:dev_password@localhost:5432/inventory_test_db"
)

# Safety check: never allow tests to run against development DB
database_name = make_url(TEST_DATABASE_URL).database

if database_name != "inventory_test_db":
    raise RuntimeError(
        "Tests can only run against inventory_test_db!"
    )

test_engine = create_engine(TEST_DATABASE_URL)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


@pytest.fixture(scope="function")
def db():
    # Reset only the test database before each test
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def user_headers(client):
    email = "staff_test@example.com"
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Staff Test",
            "email": email,
            "password": "Test@12345"
        }
    )
    assert response.status_code == 201

    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": "Test@12345"
        }
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client, db):
    email = "admin_test@example.com"
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Admin Test",
            "email": email,
            "password": "Test@12345"
        }
    )
    assert response.status_code == 201

    user = db.query(User).filter(User.email == email).first()
    assert user is not None
    user.role = "admin"
    db.commit()

    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": "Test@12345"
        }
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def product_factory(client, admin_headers):
    products = []

    def create_product(quantity=10):
        response = client.post(
            "/api/products/",
            headers=admin_headers,
            json={
                "name": "Test Product",
                "sku": f"TEST-PRODUCT-{len(products) + 1}",
                "price": "100.00",
                "quantity": quantity
            }
        )
        assert response.status_code == 201, response.text
        product = response.json()
        products.append(product)
        return product

    return create_product


@pytest.fixture
def supplier_id(client, admin_headers):
    response = client.post(
        "/api/suppliers/",
        headers=admin_headers,
        json={
            "name": "Test Supplier",
            "email": "supplier_test@example.com",
            "phone": "555-0100",
            "address": "Test address"
        }
    )
    assert response.status_code == 200, response.text
    return response.json()["id"]