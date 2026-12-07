import pytest


def create_test_order(client, headers, product):
    response = client.post(
        "/api/orders/",
        headers=headers,
        json={
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 5
                }
            ]
        }
    )
    assert response.status_code in (200, 201), response.text
    return response.json()


def create_test_return(
    client, headers, order_id, product_id, quantity=2, reason=None
):
    return client.post(
        "/api/returns/",
        headers=headers,
        json={
            "order_id": order_id,
            "reason": reason,
            "items": [
                {
                    "product_id": product_id,
                    "quantity": quantity
                }
            ]
        }
    )


def update_return_status(client, headers, return_id, status):
    return client.patch(
        f"/api/returns/{return_id}/status",
        headers=headers,
        json={"status": status}
    )


def test_create_return_success(client, user_headers, product_factory):
    product = product_factory(quantity=20)
    order = create_test_order(client, user_headers, product)

    response = client.post(
        "/api/returns/",
        headers=user_headers,
        json={
            "order_id": order["id"],
            "reason": "Damaged product",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 2
                }
            ]
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "PENDING"
    assert response.json()["items"][0]["quantity"] == 2


def test_create_return_for_missing_order(client, user_headers):
    response = create_test_return(
        client,
        user_headers,
        order_id=99999,
        product_id=1
    )

    assert response.status_code == 404


@pytest.mark.parametrize("quantity", [0, -1])
def test_create_return_rejects_nonpositive_quantity(
    client, user_headers, quantity
):
    response = client.post(
        "/api/returns/",
        headers=user_headers,
        json={
            "order_id": 1,
            "items": [
                {
                    "product_id": 1,
                    "quantity": quantity
                }
            ]
        }
    )

    assert response.status_code == 422


def test_return_rejects_quantity_above_ordered_amount(
    client, user_headers, product_factory
):
    product = product_factory(quantity=20)
    order = create_test_order(client, user_headers, product)

    response = create_test_return(
        client,
        user_headers,
        order["id"],
        product["id"],
        quantity=6
    )

    assert response.status_code == 400
    assert "Only 5 units" in response.json()["detail"]


def test_return_rejects_product_not_in_order(
    client, user_headers, product_factory
):
    ordered_product = product_factory(quantity=20)
    other_product = product_factory(quantity=10)
    order = create_test_order(client, user_headers, ordered_product)

    response = client.post(
        "/api/returns/",
        headers=user_headers,
        json={
            "order_id": order["id"],
            "items": [
                {
                    "product_id": other_product["id"],
                    "quantity": 1
                }
            ]
        }
    )

    assert response.status_code == 400


def test_multiple_pending_returns_cannot_exceed_order_quantity(
    client, user_headers, product_factory
):
    product = product_factory(quantity=20)
    order = create_test_order(client, user_headers, product)

    first_return = create_test_return(
        client, user_headers, order["id"], product["id"], quantity=3
    )
    second_return = create_test_return(
        client, user_headers, order["id"], product["id"], quantity=3
    )

    assert first_return.status_code == 200
    assert first_return.json()["status"] == "PENDING"
    assert second_return.status_code == 400
    assert "Only 2 units" in second_return.json()["detail"]


def test_approved_and_pending_returns_cannot_exceed_order_quantity(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order = create_test_order(client, user_headers, product)
    approved_return = create_test_return(
        client, user_headers, order["id"], product["id"], quantity=2
    )
    assert approved_return.status_code == 200
    approval = update_return_status(
        client, admin_headers, approved_return.json()["id"], "APPROVED"
    )
    assert approval.status_code == 200

    pending_return = create_test_return(
        client, user_headers, order["id"], product["id"], quantity=2
    )
    assert pending_return.status_code == 200

    excessive_return = create_test_return(
        client, user_headers, order["id"], product["id"], quantity=2
    )

    assert excessive_return.status_code == 400
    assert "Only 1 units" in excessive_return.json()["detail"]


def test_rejected_return_quantity_can_be_requested_again(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order = create_test_order(client, user_headers, product)
    first_return = create_test_return(
        client, user_headers, order["id"], product["id"], quantity=5
    )
    assert first_return.status_code == 200

    rejection = update_return_status(
        client, admin_headers, first_return.json()["id"], "REJECTED"
    )
    retry = create_test_return(
        client, user_headers, order["id"], product["id"], quantity=5
    )

    assert rejection.status_code == 200
    assert retry.status_code == 200
    assert retry.json()["status"] == "PENDING"


def test_return_rejects_another_users_order(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order = create_test_order(client, admin_headers, product)

    response = create_test_return(
        client, user_headers, order["id"], product["id"]
    )

    assert response.status_code == 403


def test_cancelled_order_cannot_be_returned(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order = create_test_order(client, user_headers, product)
    cancellation = client.patch(
        f"/api/orders/{order['id']}/status",
        headers=admin_headers,
        json={"status": "CANCELLED"}
    )
    assert cancellation.status_code == 200

    response = create_test_return(
        client, user_headers, order["id"], product["id"]
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Cancelled orders cannot be returned"
    )


def test_approving_return_restores_stock(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order = create_test_order(client, user_headers, product)
    return_response = client.post(
        "/api/returns/",
        headers=user_headers,
        json={
            "order_id": order["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 2
                }
            ]
        }
    )
    assert return_response.status_code == 200, return_response.text

    return_id = return_response.json()["id"]
    response = update_return_status(
        client, admin_headers, return_id, "APPROVED"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "APPROVED"
    updated = client.get(f"/api/products/{product['id']}")
    assert updated.json()["quantity"] == 17

    movements = client.get(
        "/api/inventory/movements?limit=100",
        headers=user_headers
    )
    return_stock_ins = [
        movement
        for movement in movements.json()
        if movement["product_id"] == product["id"]
        and movement["movement_type"] == "STOCK_IN"
    ]
    assert len(return_stock_ins) == 1
    assert return_stock_ins[0]["quantity"] == 2

    audit_response = client.get(
        f"/api/audit/?action=APPROVE&entity_type=Return",
        headers=admin_headers
    )
    assert audit_response.status_code == 200
    assert any(log["entity_id"] == return_id for log in audit_response.json())

    repeated_approval = update_return_status(
        client, admin_headers, return_id, "APPROVED"
    )
    assert repeated_approval.status_code == 400
    assert client.get(
        f"/api/products/{product['id']}"
    ).json()["quantity"] == 17


def test_rejecting_return_does_not_restore_stock(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order = create_test_order(client, user_headers, product)
    return_response = client.post(
        "/api/returns/",
        headers=user_headers,
        json={
            "order_id": order["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 2
                }
            ]
        }
    )
    assert return_response.status_code == 200, return_response.text

    return_id = return_response.json()["id"]
    response = update_return_status(
        client, admin_headers, return_id, "REJECTED"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "REJECTED"
    updated = client.get(f"/api/products/{product['id']}")
    assert updated.json()["quantity"] == 15

    movements = client.get(
        "/api/inventory/movements?limit=100",
        headers=user_headers
    )
    product_movements = [
        movement
        for movement in movements.json()
        if movement["product_id"] == product["id"]
    ]
    assert [movement["movement_type"] for movement in product_movements] == [
        "STOCK_OUT"
    ]

    audit_response = client.get(
        "/api/audit/?action=REJECT&entity_type=Return",
        headers=admin_headers
    )
    assert audit_response.status_code == 200
    assert any(log["entity_id"] == return_id for log in audit_response.json())

    repeated_rejection = update_return_status(
        client, admin_headers, return_id, "REJECTED"
    )
    approval_after_rejection = update_return_status(
        client, admin_headers, return_id, "APPROVED"
    )
    assert repeated_rejection.status_code == 400
    assert approval_after_rejection.status_code == 400
    assert client.get(
        f"/api/products/{product['id']}"
    ).json()["quantity"] == 15


def test_admin_sees_all_returns_staff_sees_only_own(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    staff_order = create_test_order(client, user_headers, product)
    admin_order = create_test_order(client, admin_headers, product)
    staff_return = create_test_return(
        client, user_headers, staff_order["id"], product["id"]
    )
    admin_return = create_test_return(
        client, admin_headers, admin_order["id"], product["id"]
    )
    assert staff_return.status_code == 200
    assert admin_return.status_code == 200

    staff_response = client.get(
        "/api/returns/",
        headers=user_headers
    )
    admin_response = client.get(
        "/api/returns/",
        headers=admin_headers
    )

    assert staff_response.status_code == 200
    assert len(staff_response.json()) == 1
    assert staff_response.json()[0]["id"] == staff_return.json()["id"]
    assert admin_response.status_code == 200
    assert len(admin_response.json()) == 2


def test_staff_cannot_view_another_users_return(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order = create_test_order(client, admin_headers, product)
    return_response = create_test_return(
        client, admin_headers, order["id"], product["id"]
    )
    assert return_response.status_code == 200

    response = client.get(
        f"/api/returns/{return_response.json()['id']}",
        headers=user_headers
    )

    assert response.status_code == 403


def test_get_return_not_found(client, user_headers):
    response = client.get("/api/returns/99999", headers=user_headers)

    assert response.status_code == 404


def test_staff_cannot_approve_or_reject_return(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    order = create_test_order(client, user_headers, product)
    return_response = create_test_return(
        client, user_headers, order["id"], product["id"]
    )
    assert return_response.status_code == 200

    approval = update_return_status(
        client, user_headers, return_response.json()["id"], "APPROVED"
    )
    rejection = update_return_status(
        client, user_headers, return_response.json()["id"], "REJECTED"
    )

    assert approval.status_code == 403
    assert rejection.status_code == 403


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("get", "/api/returns/", None),
        ("get", "/api/returns/1", None),
        (
            "post",
            "/api/returns/",
            {"order_id": 1, "items": [{"product_id": 1, "quantity": 1}]}
        ),
        (
            "patch",
            "/api/returns/1/status",
            {"status": "APPROVED"}
        ),
    ]
)
def test_return_endpoints_require_authentication(
    client, method, path, payload
):
    response = getattr(client, method)(path, json=payload) if payload else (
        getattr(client, method)(path)
    )

    assert response.status_code in (401, 403)
