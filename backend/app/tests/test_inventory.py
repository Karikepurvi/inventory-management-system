def test_stock_in_success(client, admin_headers, product_factory):
    product = product_factory(quantity=10)

    response = client.post(
        "/api/inventory/stock-in",
        headers=admin_headers,
        json={
            "product_id": product["id"],
            "quantity": 5,
            "reason": "New stock"
        }
    )

    assert response.status_code == 200
    updated = client.get(f"/api/products/{product['id']}")
    assert updated.json()["quantity"] == 15


def test_stock_out_success(client, admin_headers, product_factory):
    product = product_factory(quantity=20)

    response = client.post(
        "/api/inventory/stock-out",
        headers=admin_headers,
        json={
            "product_id": product["id"],
            "quantity": 5,
            "reason": "Stock issued"
        }
    )

    assert response.status_code == 200
    updated = client.get(f"/api/products/{product['id']}")
    assert updated.json()["quantity"] == 15


def test_stock_out_fails_with_insufficient_stock(
    client, admin_headers, product_factory
):
    product = product_factory(quantity=2)

    response = client.post(
        "/api/inventory/stock-out",
        headers=admin_headers,
        json={
            "product_id": product["id"],
            "quantity": 5,
            "reason": "Stock issued"
        }
    )

    assert response.status_code == 400
    updated = client.get(f"/api/products/{product['id']}")
    assert updated.json()["quantity"] == 2


def test_staff_cannot_adjust_stock(client, user_headers, product_factory):
    product = product_factory(quantity=10)

    response = client.post(
        "/api/inventory/stock-in",
        headers=user_headers,
        json={
            "product_id": product["id"],
            "quantity": 5,
            "reason": "Unauthorized stock"
        }
    )

    assert response.status_code == 403


def test_stock_in_rejects_missing_product(client, admin_headers):
    response = client.post(
        "/api/inventory/stock-in",
        headers=admin_headers,
        json={
            "product_id": 99999,
            "quantity": 1
        }
    )

    assert response.status_code == 404


def test_stock_out_rejects_missing_product(client, admin_headers):
    response = client.post(
        "/api/inventory/stock-out",
        headers=admin_headers,
        json={
            "product_id": 99999,
            "quantity": 1
        }
    )

    assert response.status_code == 404


def test_get_stock_not_found(client, user_headers):
    response = client.get(
        "/api/inventory/stock/99999",
        headers=user_headers
    )

    assert response.status_code == 404


def test_list_stock_movements(client, admin_headers, product_factory):
    product = product_factory(quantity=10)
    stock_in = client.post(
        "/api/inventory/stock-in",
        headers=admin_headers,
        json={
            "product_id": product["id"],
            "quantity": 2
        }
    )
    stock_out = client.post(
        "/api/inventory/stock-out",
        headers=admin_headers,
        json={
            "product_id": product["id"],
            "quantity": 1
        }
    )
    assert stock_in.status_code == 200
    assert stock_out.status_code == 200

    response = client.get(
        "/api/inventory/movements",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert {movement["movement_type"] for movement in response.json()} == {
        "STOCK_IN",
        "STOCK_OUT"
    }
