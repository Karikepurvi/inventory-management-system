import pytest


def create_test_purchase_order(
    client, admin_headers, supplier_id, product
):
    response = client.post(
        "/api/purchase-orders/",
        headers=admin_headers,
        json={
            "supplier_id": supplier_id,
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 10,
                    "unit_price": "80.00"
                }
            ]
        }
    )
    assert response.status_code in (200, 201), response.text
    return response.json()


def test_create_purchase_order(
    client, admin_headers, supplier_id, product_factory
):
    product = product_factory(quantity=10)

    response = create_test_purchase_order(
        client, admin_headers, supplier_id, product
    )

    assert response["status"] == "PENDING"
    assert response["total_amount"] == "800.00"


def test_staff_cannot_create_purchase_order(
    client, user_headers, supplier_id, product_factory
):
    product = product_factory(quantity=10)

    response = client.post(
        "/api/purchase-orders/",
        headers=user_headers,
        json={
            "supplier_id": supplier_id,
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 10,
                    "unit_price": "80.00"
                }
            ]
        }
    )

    assert response.status_code == 403


def test_receiving_approved_purchase_order_adds_stock(
    client, admin_headers, supplier_id, product_factory
):
    product = product_factory(quantity=10)
    purchase_order = create_test_purchase_order(
        client, admin_headers, supplier_id, product
    )
    order_id = purchase_order["id"]

    approval = client.patch(
        f"/api/purchase-orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "APPROVED"}
    )
    assert approval.status_code == 200

    response = client.post(
        f"/api/purchase-orders/{order_id}/receive",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "RECEIVED"
    updated = client.get(f"/api/products/{product['id']}")
    assert updated.json()["quantity"] == 20


def test_cancelling_purchase_order_leaves_stock_unchanged(
    client, admin_headers, supplier_id, product_factory
):
    product = product_factory(quantity=10)
    purchase_order = create_test_purchase_order(
        client, admin_headers, supplier_id, product
    )

    response = client.patch(
        f"/api/purchase-orders/{purchase_order['id']}/status",
        headers=admin_headers,
        json={"status": "CANCELLED"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"
    updated = client.get(f"/api/products/{product['id']}")
    assert updated.json()["quantity"] == 10


def test_purchase_order_total_with_multiple_items_and_no_early_stock_change(
    client, admin_headers, supplier_id, product_factory
):
    first_product = product_factory(quantity=10)
    second_product = product_factory(quantity=4)

    response = client.post(
        "/api/purchase-orders/",
        headers=admin_headers,
        json={
            "supplier_id": supplier_id,
            "items": [
                {
                    "product_id": first_product["id"],
                    "quantity": 10,
                    "unit_price": "80.00"
                },
                {
                    "product_id": second_product["id"],
                    "quantity": 3,
                    "unit_price": "20.00"
                }
            ]
        }
    )

    assert response.status_code == 200
    assert response.json()["total_amount"] == "860.00"
    assert len(response.json()["items"]) == 2
    assert client.get(
        f"/api/products/{first_product['id']}"
    ).json()["quantity"] == 10
    assert client.get(
        f"/api/products/{second_product['id']}"
    ).json()["quantity"] == 4


def test_create_purchase_order_rejects_missing_supplier(
    client, admin_headers, product_factory
):
    product = product_factory(quantity=10)

    response = client.post(
        "/api/purchase-orders/",
        headers=admin_headers,
        json={
            "supplier_id": 99999,
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 1,
                    "unit_price": "80.00"
                }
            ]
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Supplier not found"


def test_create_purchase_order_rejects_missing_product(
    client, admin_headers, supplier_id
):
    response = client.post(
        "/api/purchase-orders/",
        headers=admin_headers,
        json={
            "supplier_id": supplier_id,
            "items": [
                {
                    "product_id": 99999,
                    "quantity": 1,
                    "unit_price": "80.00"
                }
            ]
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Product 99999 not found"
    assert client.get(
        "/api/purchase-orders/",
        headers=admin_headers
    ).json() == []


@pytest.mark.parametrize(
    "items",
    [
        [],
        [{"product_id": 1, "quantity": 0, "unit_price": "80.00"}],
        [{"product_id": 1, "quantity": 1, "unit_price": "0.00"}],
    ]
)
def test_create_purchase_order_rejects_invalid_items(
    client, admin_headers, supplier_id, items
):
    response = client.post(
        "/api/purchase-orders/",
        headers=admin_headers,
        json={
            "supplier_id": supplier_id,
            "items": items
        }
    )

    assert response.status_code == 422


def test_list_and_get_purchase_order(
    client, admin_headers, supplier_id, product_factory
):
    product = product_factory(quantity=10)
    purchase_order = create_test_purchase_order(
        client, admin_headers, supplier_id, product
    )

    list_response = client.get(
        "/api/purchase-orders/",
        headers=admin_headers
    )
    detail_response = client.get(
        f"/api/purchase-orders/{purchase_order['id']}",
        headers=admin_headers
    )

    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    assert detail_response.status_code == 200
    assert detail_response.json()["id"] == purchase_order["id"]


def test_get_purchase_order_not_found(client, admin_headers):
    response = client.get(
        "/api/purchase-orders/99999",
        headers=admin_headers
    )

    assert response.status_code == 404


def test_purchase_order_status_update_rejects_invalid_transitions(
    client, admin_headers, supplier_id, product_factory
):
    product = product_factory(quantity=10)
    purchase_order = create_test_purchase_order(
        client, admin_headers, supplier_id, product
    )
    order_id = purchase_order["id"]

    invalid_status = client.patch(
        f"/api/purchase-orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "INVALID"}
    )
    disallowed_transition = client.patch(
        f"/api/purchase-orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "RECEIVED"}
    )

    assert invalid_status.status_code == 422
    assert disallowed_transition.status_code == 400
    assert disallowed_transition.json()["detail"] == (
        "Pending orders can only be approved or cancelled"
    )


def test_approved_purchase_order_cannot_be_updated_again(
    client, admin_headers, supplier_id, product_factory
):
    product = product_factory(quantity=10)
    purchase_order = create_test_purchase_order(
        client, admin_headers, supplier_id, product
    )
    order_id = purchase_order["id"]

    approval = client.patch(
        f"/api/purchase-orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "APPROVED"}
    )
    response = client.patch(
        f"/api/purchase-orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "CANCELLED"}
    )

    assert approval.status_code == 200
    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Only pending purchase orders can be updated"
    )
    assert client.get(
        f"/api/purchase-orders/{order_id}",
        headers=admin_headers
    ).json()["status"] == "APPROVED"


def test_purchase_order_status_update_not_found(client, admin_headers):
    response = client.patch(
        "/api/purchase-orders/99999/status",
        headers=admin_headers,
        json={"status": "APPROVED"}
    )

    assert response.status_code == 404


def test_receiving_pending_purchase_order_is_rejected(
    client, admin_headers, supplier_id, product_factory
):
    product = product_factory(quantity=10)
    purchase_order = create_test_purchase_order(
        client, admin_headers, supplier_id, product
    )

    response = client.post(
        f"/api/purchase-orders/{purchase_order['id']}/receive",
        headers=admin_headers
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Only approved purchase orders can be received"
    )
    assert client.get(
        f"/api/products/{product['id']}"
    ).json()["quantity"] == 10


def test_purchase_order_cannot_be_received_twice(
    client, admin_headers, supplier_id, product_factory
):
    product = product_factory(quantity=10)
    purchase_order = create_test_purchase_order(
        client, admin_headers, supplier_id, product
    )
    order_id = purchase_order["id"]
    approval = client.patch(
        f"/api/purchase-orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "APPROVED"}
    )
    assert approval.status_code == 200

    first_receipt = client.post(
        f"/api/purchase-orders/{order_id}/receive",
        headers=admin_headers
    )
    second_receipt = client.post(
        f"/api/purchase-orders/{order_id}/receive",
        headers=admin_headers
    )

    assert first_receipt.status_code == 200
    assert second_receipt.status_code == 400
    assert second_receipt.json()["detail"] == (
        "Only approved purchase orders can be received"
    )
    assert client.get(
        f"/api/products/{product['id']}"
    ).json()["quantity"] == 20


def test_receive_purchase_order_not_found(client, admin_headers):
    response = client.post(
        "/api/purchase-orders/99999/receive",
        headers=admin_headers
    )

    assert response.status_code == 404


def test_staff_cannot_update_or_receive_purchase_order(
    client, user_headers, admin_headers, supplier_id, product_factory
):
    product = product_factory(quantity=10)
    purchase_order = create_test_purchase_order(
        client, admin_headers, supplier_id, product
    )
    order_id = purchase_order["id"]

    update_response = client.patch(
        f"/api/purchase-orders/{order_id}/status",
        headers=user_headers,
        json={"status": "APPROVED"}
    )
    receive_response = client.post(
        f"/api/purchase-orders/{order_id}/receive",
        headers=user_headers
    )

    assert update_response.status_code == 403
    assert receive_response.status_code == 403
    assert client.get(
        f"/api/purchase-orders/{order_id}",
        headers=admin_headers
    ).json()["status"] == "PENDING"


def test_staff_cannot_list_or_view_purchase_orders(
    client, user_headers, admin_headers, supplier_id, product_factory
):
    product = product_factory(quantity=10)
    purchase_order = create_test_purchase_order(
        client, admin_headers, supplier_id, product
    )

    list_response = client.get(
        "/api/purchase-orders/",
        headers=user_headers
    )
    detail_response = client.get(
        f"/api/purchase-orders/{purchase_order['id']}",
        headers=user_headers
    )

    assert list_response.status_code == 403
    assert detail_response.status_code == 403


def test_purchase_order_reads_require_authentication(client):
    list_response = client.get("/api/purchase-orders/")
    detail_response = client.get("/api/purchase-orders/1")

    assert list_response.status_code in (401, 403)
    assert detail_response.status_code in (401, 403)
