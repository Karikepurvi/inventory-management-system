def test_create_order_success(client, user_headers, product_factory):
    product = product_factory(quantity=20)

    response = client.post(
        "/api/orders/",
        headers=user_headers,
        json={
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 3
                }
            ]
        }
    )

    assert response.status_code in (200, 201)
    assert response.json()["status"] == "PENDING"
    assert response.json()["total_amount"] == "300.00"
    updated = client.get(f"/api/products/{product['id']}")
    assert updated.json()["quantity"] == 17


def test_order_fails_with_insufficient_stock(
    client, user_headers, product_factory
):
    product = product_factory(quantity=2)

    response = client.post(
        "/api/orders/",
        headers=user_headers,
        json={
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 3
                }
            ]
        }
    )

    assert response.status_code == 400
    updated = client.get(f"/api/products/{product['id']}")
    assert updated.json()["quantity"] == 2


def test_cancelling_order_restores_stock(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order_response = client.post(
        "/api/orders/",
        headers=user_headers,
        json={
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 3
                }
            ]
        }
    )
    assert order_response.status_code in (200, 201), order_response.text

    response = client.patch(
        f"/api/orders/{order_response.json()['id']}/status",
        headers=admin_headers,
        json={"status": "CANCELLED"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"
    updated = client.get(f"/api/products/{product['id']}")
    assert updated.json()["quantity"] == 20


def test_staff_cannot_cancel_order(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order_response = client.post(
        "/api/orders/",
        headers=user_headers,
        json={
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 3
                }
            ]
        }
    )
    assert order_response.status_code in (200, 201), order_response.text

    response = client.patch(
        f"/api/orders/{order_response.json()['id']}/status",
        headers=user_headers,
        json={"status": "CANCELLED"}
    )

    assert response.status_code == 403


def test_get_order_not_found(client, user_headers):
    response = client.get("/api/orders/99999", headers=user_headers)

    assert response.status_code == 404


def test_staff_cannot_view_another_users_order(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order_response = client.post(
        "/api/orders/",
        headers=admin_headers,
        json={
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 1
                }
            ]
        }
    )
    assert order_response.status_code == 200, order_response.text

    response = client.get(
        f"/api/orders/{order_response.json()['id']}",
        headers=user_headers
    )

    assert response.status_code == 403


def test_cannot_cancel_order_twice(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order_response = client.post(
        "/api/orders/",
        headers=user_headers,
        json={
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 1
                }
            ]
        }
    )
    assert order_response.status_code == 200, order_response.text
    order_id = order_response.json()["id"]

    first_response = client.patch(
        f"/api/orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "CANCELLED"}
    )
    assert first_response.status_code == 200

    response = client.patch(
        f"/api/orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "CANCELLED"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Order is already cancelled"
