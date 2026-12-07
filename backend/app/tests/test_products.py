def get_auth_headers(client):
    client.post(
        "/api/auth/register",
        json={
            "name": "Product Tester",
            "email": "product_test@example.com",
            "password": "Test@12345"
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "product_test@example.com",
            "password": "Test@12345"
        }
    )

    token = login_response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def create_product(client, headers):
    return client.post(
        "/api/products/",
        headers=headers,
        json={
            "name": "Test Laptop",
            "sku": "LAP-TEST-001",
            "price": 55000.00,
            "quantity": 10
        }
    )


def test_create_product(client):
    headers = get_auth_headers(client)

    response = create_product(client, headers)

    assert response.status_code == 201
    assert response.json()["name"] == "Test Laptop"
    assert response.json()["quantity"] == 10


def test_create_product_without_token(client):
    response = client.post(
        "/api/products/",
        json={
            "name": "Test Laptop",
            "sku": "LAP-TEST-002",
            "price": 55000.00,
            "quantity": 10
        }
    )

    assert response.status_code in (401, 403)


def test_duplicate_product_sku(client):
    headers = get_auth_headers(client)

    create_product(client, headers)

    response = client.post(
        "/api/products/",
        headers=headers,
        json={
            "name": "Another Laptop",
            "sku": "LAP-TEST-001",
            "price": 60000.00,
            "quantity": 5
        }
    )

    assert response.status_code == 409


def test_get_all_products(client):
    headers = get_auth_headers(client)
    create_product(client, headers)

    response = client.get("/api/products/")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_product_by_id(client):
    headers = get_auth_headers(client)
    created = create_product(client, headers)

    product_id = created.json()["id"]

    response = client.get(f"/api/products/{product_id}")

    assert response.status_code == 200
    assert response.json()["id"] == product_id


def test_update_product(client):
    headers = get_auth_headers(client)
    created = create_product(client, headers)

    product_id = created.json()["id"]

    response = client.put(
        f"/api/products/{product_id}",
        headers=headers,
        json={
            "name": "Updated Laptop",
            "sku": "LAP-TEST-001",
            "price": 60000.00,
            "quantity": 15
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Laptop"
    assert response.json()["quantity"] == 15


def test_delete_product(client):
    headers = get_auth_headers(client)
    created = create_product(client, headers)

    product_id = created.json()["id"]

    response = client.delete(
        f"/api/products/{product_id}",
        headers=headers
    )

    assert response.status_code == 204

    get_response = client.get(f"/api/products/{product_id}")

    assert get_response.status_code == 404


def test_invalid_product_price(client):
    headers = get_auth_headers(client)

    response = client.post(
        "/api/products/",
        headers=headers,
        json={
            "name": "Invalid Laptop",
            "sku": "LAP-INVALID",
            "price": -100,
            "quantity": 5
        }
    )

    assert response.status_code == 422


def test_get_product_not_found(client):
    response = client.get("/api/products/99999")

    assert response.status_code == 404


def test_update_product_not_found(client):
    headers = get_auth_headers(client)

    response = client.put(
        "/api/products/99999",
        headers=headers,
        json={
            "name": "Missing Laptop",
            "sku": "LAP-MISSING",
            "price": 100.00,
            "quantity": 1
        }
    )

    assert response.status_code == 404


def test_delete_product_not_found(client):
    headers = get_auth_headers(client)

    response = client.delete(
        "/api/products/99999",
        headers=headers
    )

    assert response.status_code == 404


def test_update_product_with_duplicate_sku(client):
    headers = get_auth_headers(client)
    first_product = create_product(client, headers).json()
    second_response = client.post(
        "/api/products/",
        headers=headers,
        json={
            "name": "Second Laptop",
            "sku": "LAP-TEST-002",
            "price": 60000.00,
            "quantity": 5
        }
    )
    assert second_response.status_code == 201

    response = client.put(
        f"/api/products/{first_product['id']}",
        headers=headers,
        json={
            "name": "Updated Laptop",
            "sku": "LAP-TEST-002",
            "price": 60000.00,
            "quantity": 15
        }
    )

    assert response.status_code == 409