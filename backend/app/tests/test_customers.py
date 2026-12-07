def create_customer(
    client,
    admin_headers,
    email="customer1@example.com",
    name="Rahul Sharma"
):
    return client.post(
        "/api/customers/",
        headers=admin_headers,
        json={
            "name": name,
            "email": email,
            "phone": "9876543210",
            "address": "Mumbai"
        }
    )


def test_create_customer(client, admin_headers):
    response = create_customer(client, admin_headers)

    assert response.status_code == 200
    assert response.json()["name"] == "Rahul Sharma"
    assert response.json()["email"] == "customer1@example.com"


def test_duplicate_customer_email(client, admin_headers):
    create_customer(client, admin_headers)

    response = create_customer(client, admin_headers)

    assert response.status_code == 400
    assert response.json()["detail"] == "Email already registered"


def test_staff_cannot_create_customer(client, user_headers):
    response = client.post(
        "/api/customers/",
        headers=user_headers,
        json={
            "name": "Rahul Sharma",
            "email": "customer1@example.com",
            "phone": "9876543210",
            "address": "Mumbai"
        }
    )

    assert response.status_code == 403


def test_get_all_customers(client, admin_headers):
    create_customer(client, admin_headers)
    create_customer(
        client,
        admin_headers,
        email="customer2@example.com",
        name="Asha Patel"
    )

    response = client.get("/api/customers/", headers=admin_headers)

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert {customer["name"] for customer in response.json()} == {
        "Rahul Sharma",
        "Asha Patel"
    }


def test_search_customers_by_name(client, admin_headers):
    create_customer(client, admin_headers)
    create_customer(
        client,
        admin_headers,
        email="customer2@example.com",
        name="Asha Patel"
    )

    response = client.get(
        "/api/customers/?search=Rahul",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert [customer["name"] for customer in response.json()] == [
        "Rahul Sharma"
    ]


def test_customer_pagination(client, admin_headers):
    create_customer(client, admin_headers, name="Customer One")
    create_customer(
        client,
        admin_headers,
        email="customer2@example.com",
        name="Customer Two"
    )
    create_customer(
        client,
        admin_headers,
        email="customer3@example.com",
        name="Customer Three"
    )

    response = client.get(
        "/api/customers/?skip=1&limit=1",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert [customer["name"] for customer in response.json()] == [
        "Customer Two"
    ]


def test_get_customer_by_id(client, admin_headers):
    created = create_customer(client, admin_headers).json()

    response = client.get(
        f"/api/customers/{created['id']}",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_customer_not_found(client, admin_headers):
    response = client.get("/api/customers/99999", headers=admin_headers)

    assert response.status_code == 404


def test_update_customer(client, admin_headers):
    customer = create_customer(client, admin_headers).json()

    response = client.put(
        f"/api/customers/{customer['id']}",
        headers=admin_headers,
        json={
            "name": "Updated Customer",
            "email": "updated_customer@example.com"
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Customer"
    assert response.json()["email"] == "updated_customer@example.com"


def test_update_customer_with_duplicate_email(client, admin_headers):
    customer = create_customer(client, admin_headers).json()
    existing = create_customer(
        client,
        admin_headers,
        email="customer2@example.com",
        name="Existing Customer"
    ).json()

    response = client.put(
        f"/api/customers/{customer['id']}",
        headers=admin_headers,
        json={"email": existing["email"]}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Email already registered"


def test_delete_customer(client, admin_headers):
    customer = create_customer(client, admin_headers).json()

    response = client.delete(
        f"/api/customers/{customer['id']}",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert client.get(
        f"/api/customers/{customer['id']}",
        headers=admin_headers
    ).status_code == 404


def test_delete_customer_not_found(client, admin_headers):
    response = client.delete("/api/customers/99999", headers=admin_headers)

    assert response.status_code == 404


def test_staff_cannot_update_customer(
    client, admin_headers, user_headers
):
    customer = create_customer(client, admin_headers).json()

    response = client.put(
        f"/api/customers/{customer['id']}",
        headers=user_headers,
        json={"name": "Unauthorized Update"}
    )

    assert response.status_code == 403


def test_staff_cannot_delete_customer(
    client, admin_headers, user_headers
):
    customer = create_customer(client, admin_headers).json()

    response = client.delete(
        f"/api/customers/{customer['id']}",
        headers=user_headers
    )

    assert response.status_code == 403
