import pytest


def create_audit_log(client, admin_headers):
    response = client.post(
        "/api/audit/test",
        headers=admin_headers
    )
    assert response.status_code == 200, response.text
    return response


def test_create_audit_log(client, admin_headers):
    response = create_audit_log(client, admin_headers)

    assert response.json()["message"] == "Audit log created successfully"

    logs_response = client.get(
        "/api/audit/",
        headers=admin_headers
    )
    assert logs_response.status_code == 200
    assert len(logs_response.json()) == 1
    log = logs_response.json()[0]
    assert log["action"] == "TEST"
    assert log["entity_type"] == "System"
    assert log["description"] == "Testing audit logging"


def test_audit_log_filters(
    client, admin_headers, product_factory
):
    create_audit_log(client, admin_headers)
    product_factory()
    user = client.get(
        "/api/auth/me",
        headers=admin_headers
    ).json()

    response = client.get(
        f"/api/audit/?user_id={user['id']}&action=create&entity_type=product",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["action"] == "CREATE"
    assert response.json()[0]["entity_type"] == "Product"
    assert response.json()[0]["user_id"] == user["id"]

    action_filter = client.get(
        "/api/audit/?action=TEST",
        headers=admin_headers
    )
    entity_filter = client.get(
        "/api/audit/?entity_type=System",
        headers=admin_headers
    )
    assert len(action_filter.json()) == 1
    assert len(entity_filter.json()) == 1


def test_audit_log_pagination(client, admin_headers):
    for _ in range(3):
        create_audit_log(client, admin_headers)

    first_page = client.get(
        "/api/audit/?skip=0&limit=2",
        headers=admin_headers
    )
    second_page = client.get(
        "/api/audit/?skip=2&limit=2",
        headers=admin_headers
    )

    assert first_page.status_code == 200
    assert second_page.status_code == 200
    assert len(first_page.json()) == 2
    assert len(second_page.json()) == 1
    assert {
        log["id"] for log in first_page.json()
    }.isdisjoint(
        {log["id"] for log in second_page.json()}
    )


def test_audit_endpoints_require_admin(client):
    for method, path in (
        ("post", "/api/audit/test"),
        ("get", "/api/audit/")
    ):
        response = getattr(client, method)(path)
        assert response.status_code in (401, 403)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/api/audit/test"),
        ("get", "/api/audit/"),
    ]
)
def test_staff_cannot_access_audit_logs(
    client, user_headers, method, path
):
    response = getattr(client, method)(
        path,
        headers=user_headers
    )

    assert response.status_code == 403
