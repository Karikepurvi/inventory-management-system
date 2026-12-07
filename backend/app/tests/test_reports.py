
from datetime import date
from decimal import Decimal

import pytest

from app.modules.reports.schemas import (
    DashboardSummary,
    InventoryValuation,
    LowStockResponse,
)


# -----------------------------
# Helper functions
# -----------------------------

def create_product(client, admin_headers, sku="REPORT-P001",
                   name="Report Product", price=25.50, quantity=10):
    response = client.post(
        "/api/products/",
        headers=admin_headers,
        json={
            "name": name,
            "sku": sku,
            "price": price,
            "quantity": quantity,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def create_customer(client, admin_headers):
    response = client.post(
        "/api/customers/",
        headers=admin_headers,
        json={
            "name": "Report Customer",
            "email": "report_customer@example.com",
            "phone": "9876543210",
            "address": "Mumbai",
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def create_supplier(client, admin_headers):
    response = client.post(
        "/api/suppliers/",
        headers=admin_headers,
        json={
            "name": "Report Supplier",
            "email": "report_supplier@example.com",
            "phone": "9876543210",
            "address": "Mumbai",
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def create_order(client, admin_headers, product_id):
    response = client.post(
        "/api/orders/",
        headers=admin_headers,
        json={
            "items": [
                {
                    "product_id": product_id,
                    "quantity": 2,
                }
            ]
        },
    )
    assert response.status_code == 200, response.text

    order = response.json()

    # Sales report includes CONFIRMED, SHIPPED and DELIVERED orders.
    status_response = client.patch(
        f"/api/orders/{order['id']}/status",
        headers=admin_headers,
        json={"status": "CONFIRMED"},
    )
    assert status_response.status_code == 200, status_response.text

    return order


def create_purchase_order(client, admin_headers, supplier_id, product_id):
    response = client.post(
        "/api/purchase-orders/",
        headers=admin_headers,
        json={
            "supplier_id": supplier_id,
            "items": [
                {
                    "product_id": product_id,
                    "quantity": 3,
                    "unit_price": 10,
                }
            ],
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


# -----------------------------
# Dashboard Summary
# -----------------------------

def test_dashboard_summary(client, admin_headers):
    create_product(client, admin_headers)
    create_customer(client, admin_headers)
    supplier = create_supplier(client, admin_headers)

    product_response = client.get(
        "/api/products/",
        headers=admin_headers,
    )
    product_id = product_response.json()[0]["id"]

    create_order(client, admin_headers, product_id)
    create_purchase_order(
        client, admin_headers, supplier["id"], product_id
    )

    response = client.get(
        "/api/reports/dashboard",
        headers=admin_headers,
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total_products"] == 1
    assert data["total_customers"] == 1
    assert data["total_suppliers"] == 1
    assert data["total_orders"] == 1
    assert data["total_purchase_orders"] == 1


# -----------------------------
# Inventory Valuation
# -----------------------------

def test_inventory_valuation(client, admin_headers):
    create_product(
        client,
        admin_headers,
        price=25.50,
        quantity=10,
    )

    response = client.get(
        "/api/reports/inventory-valuation",
        headers=admin_headers,
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total_products"] == 1
    assert data["total_stock"] == 10
    assert Decimal(str(data["total_value"])) == Decimal("255.00")


def test_inventory_valuation_empty_database(client, admin_headers):
    response = client.get(
        "/api/reports/inventory-valuation",
        headers=admin_headers,
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total_products"] == 0
    assert data["total_stock"] == 0
    assert Decimal(str(data["total_value"])) == Decimal("0")


# -----------------------------
# Low Stock Report
# -----------------------------

def test_low_stock_report(client, admin_headers):
    create_product(
        client,
        admin_headers,
        sku="LOW-P001",
        name="Low Stock Product",
        quantity=2,
    )
    create_product(
        client,
        admin_headers,
        sku="HIGH-P001",
        name="Healthy Stock Product",
        quantity=10,
    )

    response = client.get(
        "/api/reports/low-stock?threshold=5",
        headers=admin_headers,
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1
    assert data[0]["product_name"] == "Low Stock Product"
    assert data[0]["quantity"] == 2


def test_low_stock_report_custom_threshold(client, admin_headers):
    create_product(
        client,
        admin_headers,
        sku="LOW-P002",
        name="Custom Threshold Product",
        quantity=7,
    )

    response = client.get(
        "/api/reports/low-stock?threshold=8",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_low_stock_report_invalid_threshold(client, admin_headers):
    response = client.get(
        "/api/reports/low-stock?threshold=-1",
        headers=admin_headers,
    )

    assert response.status_code == 422


# -----------------------------
# Sales Report
# -----------------------------

def test_sales_report(client, admin_headers):
    product = create_product(client, admin_headers)
    create_order(client, admin_headers, product["id"])

    response = client.get(
        "/api/reports/sales",
        headers=admin_headers,
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total_orders"] == 1
    assert Decimal(str(data["total_sales"])) == Decimal("51.00")


def test_sales_report_date_filter(client, admin_headers):
    product = create_product(client, admin_headers)
    create_order(client, admin_headers, product["id"])

    today = date.today().isoformat()

    response = client.get(
        f"/api/reports/sales?start_date={today}&end_date={today}",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["total_orders"] == 1


def test_sales_report_no_matching_dates(client, admin_headers):
    response = client.get(
        "/api/reports/sales?start_date=2000-01-01&end_date=2000-01-02",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["total_orders"] == 0
    assert Decimal(str(response.json()["total_sales"])) == Decimal("0")


# -----------------------------
# Purchase Report
# -----------------------------

def test_purchase_report(client, admin_headers):
    supplier = create_supplier(client, admin_headers)
    product = create_product(client, admin_headers)

    create_purchase_order(
        client,
        admin_headers,
        supplier["id"],
        product["id"],
    )

    response = client.get(
        "/api/reports/purchases",
        headers=admin_headers,
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total_purchase_orders"] == 1
    assert Decimal(str(data["total_purchase_amount"])) == Decimal("30.00")


def test_purchase_report_date_filter(client, admin_headers):
    supplier = create_supplier(client, admin_headers)
    product = create_product(client, admin_headers)

    create_purchase_order(
        client,
        admin_headers,
        supplier["id"],
        product["id"],
    )

    today = date.today().isoformat()

    response = client.get(
        f"/api/reports/purchases?start_date={today}&end_date={today}",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["total_purchase_orders"] == 1


def test_purchase_report_no_matching_dates(client, admin_headers):
    response = client.get(
        "/api/reports/purchases?start_date=2000-01-01&end_date=2000-01-02",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["total_purchase_orders"] == 0
    assert Decimal(
        str(response.json()["total_purchase_amount"])
    ) == Decimal("0")


# -----------------------------
# Authorization
# -----------------------------

@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/reports/dashboard",
        "/api/reports/inventory-valuation",
        "/api/reports/low-stock",
        "/api/reports/sales",
        "/api/reports/purchases",
    ],
)
def test_reports_require_authentication(client, endpoint):
    response = client.get(endpoint)
    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/reports/dashboard",
        "/api/reports/inventory-valuation",
        "/api/reports/low-stock",
        "/api/reports/sales",
        "/api/reports/purchases",
    ],
)
def test_staff_cannot_access_reports(client, user_headers, endpoint):
    response = client.get(
        endpoint,
        headers=user_headers,
    )
    assert response.status_code == 403


# -----------------------------
# Pydantic Schema Tests
# -----------------------------

def test_dashboard_summary_schema():
    data = DashboardSummary(
        total_products=10,
        total_customers=5,
        total_suppliers=3,
        total_orders=20,
        total_purchase_orders=8,
    )

    assert data.total_products == 10
    assert data.total_customers == 5
    assert data.total_suppliers == 3
    assert data.total_orders == 20
    assert data.total_purchase_orders == 8


def test_inventory_valuation_schema():
    data = InventoryValuation(
        total_products=10,
        total_stock=100,
        total_value=Decimal("25000.50"),
    )

    assert data.total_products == 10
    assert data.total_stock == 100
    assert data.total_value == Decimal("25000.50")


def test_low_stock_response_schema():
    data = LowStockResponse(
        product_id=1,
        product_name="Test Product",
        quantity=3,
    )

    assert data.product_id == 1
    assert data.product_name == "Test Product"
    assert data.quantity == 3
