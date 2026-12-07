import pytest


def create_order(client, headers, product_id):
    response = client.post(
        "/api/orders/",
        headers=headers,
        json={
            "items": [
                {
                    "product_id": product_id,
                    "quantity": 1
                }
            ]
        }
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_list_user_notifications(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=20)
    create_order(client, user_headers, product["id"])

    response = client.get(
        "/api/notifications/",
        headers=user_headers
    )
    admin_response = client.get(
        "/api/notifications/",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["notification_type"] == "ORDER"
    assert admin_response.status_code == 200
    assert admin_response.json() == []


def test_unread_count_and_mark_notification_as_read(
    client, user_headers, product_factory
):
    product = product_factory(quantity=20)
    create_order(client, user_headers, product["id"])
    create_order(client, user_headers, product["id"])
    notifications = client.get(
        "/api/notifications/",
        headers=user_headers
    ).json()

    count_response = client.get(
        "/api/notifications/unread-count",
        headers=user_headers
    )
    assert count_response.status_code == 200
    assert count_response.json()["unread_count"] == 2

    response = client.patch(
        f"/api/notifications/{notifications[0]['id']}/read",
        headers=user_headers
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Notification marked as read"
    count_response = client.get(
        "/api/notifications/unread-count",
        headers=user_headers
    )
    assert count_response.json()["unread_count"] == 1


def test_mark_all_notifications_read_is_user_scoped(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=5)
    check_response = client.post(
        "/api/notifications/check-low-stock",
        headers=admin_headers
    )
    assert check_response.status_code == 200
    create_order(client, user_headers, product["id"])

    response = client.patch(
        "/api/notifications/read-all",
        headers=user_headers
    )

    assert response.status_code == 200
    assert response.json()["message"] == "All notifications marked as read"
    user_count = client.get(
        "/api/notifications/unread-count",
        headers=user_headers
    )
    admin_count = client.get(
        "/api/notifications/unread-count",
        headers=admin_headers
    )
    assert user_count.json()["unread_count"] == 0
    assert admin_count.json()["unread_count"] == 1


def test_user_cannot_read_another_users_notification(
    client, user_headers, admin_headers, product_factory
):
    product = product_factory(quantity=5)
    client.post(
        "/api/notifications/check-low-stock",
        headers=admin_headers
    )
    notification = client.get(
        "/api/notifications/",
        headers=admin_headers
    ).json()[0]

    response = client.patch(
        f"/api/notifications/{notification['id']}/read",
        headers=user_headers
    )

    assert response.status_code == 404
    assert client.get(
        "/api/notifications/unread-count",
        headers=admin_headers
    ).json()["unread_count"] == 1


def test_low_stock_check_creates_and_updates_one_alert(
    client, admin_headers, product_factory
):
    product = product_factory(quantity=5)

    response = client.post(
        "/api/notifications/check-low-stock",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Low-stock check completed",
        "products_checked": 1
    }

    notifications = client.get(
        "/api/notifications/",
        headers=admin_headers
    ).json()
    assert len(notifications) == 1
    assert notifications[0]["notification_type"] == "LOW_STOCK"
    assert notifications[0]["entity_id"] == product["id"]
    assert "Only 5 units remaining." in notifications[0]["message"]

    repeated = client.post(
        "/api/notifications/check-low-stock",
        headers=admin_headers
    )
    assert repeated.status_code == 200
    assert len(
        client.get(
            "/api/notifications/",
            headers=admin_headers
        ).json()
    ) == 1

    update_response = client.put(
        f"/api/products/{product['id']}",
        headers=admin_headers,
        json={
            "name": product["name"],
            "sku": product["sku"],
            "price": product["price"],
            "quantity": 3
        }
    )
    assert update_response.status_code == 200

    client.post(
        "/api/notifications/check-low-stock",
        headers=admin_headers
    )
    updated_notifications = client.get(
        "/api/notifications/",
        headers=admin_headers
    ).json()
    assert len(updated_notifications) == 1
    assert "only 3 units remaining." in updated_notifications[0]["message"].lower()


def test_low_stock_check_skips_products_above_threshold(
    client, admin_headers, product_factory
):
    product_factory(quantity=6)

    response = client.post(
        "/api/notifications/check-low-stock",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["products_checked"] == 0
    assert client.get(
        "/api/notifications/",
        headers=admin_headers
    ).json() == []


def test_staff_cannot_check_low_stock(client, user_headers):
    response = client.post(
        "/api/notifications/check-low-stock",
        headers=user_headers
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/notifications/"),
        ("get", "/api/notifications/unread-count"),
        ("patch", "/api/notifications/1/read"),
        ("patch", "/api/notifications/read-all"),
        ("post", "/api/notifications/check-low-stock"),
    ]
)
def test_notifications_require_authentication(client, method, path):
    response = getattr(client, method)(path)

    assert response.status_code in (401, 403)
