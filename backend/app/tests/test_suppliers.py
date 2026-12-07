def create_supplier(
    client,
    admin_headers,
    email="supplier1@example.com",
    name="ABC Electronics"
):
    return client.post(
        "/api/suppliers/",
        headers=admin_headers,
        json={
            "name": name,
            "email": email,
            "phone": "9876543210",
            "address": "Mumbai"
        }
    )


def test_create_supplier(client, admin_headers):
    response = create_supplier(client, admin_headers)

    assert response.status_code == 200
    assert response.json()["name"] == "ABC Electronics"


def test_duplicate_supplier_email(client, admin_headers):
    create_supplier(client, admin_headers)

    response = create_supplier(client, admin_headers)

    assert response.status_code == 400
    assert response.json()["detail"] == "Supplier email already exists"


def test_staff_cannot_create_supplier(client, user_headers):
    response = client.post(
        "/api/suppliers/",
        headers=user_headers,
        json={
            "name": "ABC Electronics",
            "email": "supplier1@example.com",
            "phone": "9876543210",
            "address": "Mumbai"
        }
    )

    assert response.status_code == 403


def test_get_all_suppliers(client, admin_headers):
    create_supplier(client, admin_headers)
    create_supplier(
        client,
        admin_headers,
        email="supplier2@example.com",
        name="Global Components"
    )

    response = client.get("/api/suppliers/", headers=admin_headers)

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert {supplier["name"] for supplier in response.json()} == {
        "ABC Electronics",
        "Global Components"
    }


def test_search_suppliers_by_name(client, admin_headers):
    create_supplier(client, admin_headers)
    create_supplier(
        client,
        admin_headers,
        email="supplier2@example.com",
        name="Global Components"
    )

    response = client.get(
        "/api/suppliers/?search=ABC",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert [supplier["name"] for supplier in response.json()] == [
        "ABC Electronics"
    ]


def test_supplier_pagination(client, admin_headers):
    create_supplier(client, admin_headers, name="Supplier One")
    create_supplier(
        client,
        admin_headers,
        email="supplier2@example.com",
        name="Supplier Two"
    )
    create_supplier(
        client,
        admin_headers,
        email="supplier3@example.com",
        name="Supplier Three"
    )

    response = client.get(
        "/api/suppliers/?skip=1&limit=1",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert [supplier["name"] for supplier in response.json()] == [
        "Supplier Two"
    ]


def test_get_supplier_by_id(client, admin_headers):
    created = create_supplier(client, admin_headers).json()

    response = client.get(
        f"/api/suppliers/{created['id']}",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_supplier_not_found(client, admin_headers):
    response = client.get("/api/suppliers/99999", headers=admin_headers)

    assert response.status_code == 404


def test_update_supplier(client, admin_headers):
    supplier = create_supplier(client, admin_headers).json()

    response = client.put(
        f"/api/suppliers/{supplier['id']}",
        headers=admin_headers,
        json={
            "name": "Updated Supplier",
            "email": "updated_supplier@example.com"
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Supplier"
    assert response.json()["email"] == "updated_supplier@example.com"


def test_update_supplier_with_duplicate_email(client, admin_headers):
    supplier = create_supplier(client, admin_headers).json()
    existing = create_supplier(
        client,
        admin_headers,
        email="supplier2@example.com",
        name="Existing Supplier"
    ).json()

    response = client.put(
        f"/api/suppliers/{supplier['id']}",
        headers=admin_headers,
        json={"email": existing["email"]}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Supplier email already exists"


def test_delete_supplier(client, admin_headers):
    supplier = create_supplier(client, admin_headers).json()

    response = client.delete(
        f"/api/suppliers/{supplier['id']}",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert client.get(
        f"/api/suppliers/{supplier['id']}",
        headers=admin_headers
    ).status_code == 404


def test_delete_supplier_not_found(client, admin_headers):
    response = client.delete("/api/suppliers/99999", headers=admin_headers)

    assert response.status_code == 404


def test_staff_cannot_update_supplier(
    client, admin_headers, user_headers
):
    supplier = create_supplier(client, admin_headers).json()

    response = client.put(
        f"/api/suppliers/{supplier['id']}",
        headers=user_headers,
        json={"name": "Unauthorized Update"}
    )

    assert response.status_code == 403


def test_staff_cannot_delete_supplier(
    client, admin_headers, user_headers
):
    supplier = create_supplier(client, admin_headers).json()

    response = client.delete(
        f"/api/suppliers/{supplier['id']}",
        headers=user_headers
    )

    assert response.status_code == 403
