from conftest import register_and_login


def test_register_login_and_me(client):
    headers = register_and_login(client, "Kevin@Example.com")
    me = client.get("/auth/me", headers=headers).json()
    assert me["email"] == "kevin@example.com" and me["role"] == "customer"


def test_duplicate_email_is_rejected(client):
    body = {"email": "a@b.com", "full_name": "A B", "password": "password123"}
    assert client.post("/auth/register", json=body).status_code == 201
    assert client.post("/auth/register", json=body).status_code == 409


def test_wrong_password_and_bad_token(client):
    client.post(
        "/auth/register", json={"email": "a@b.com", "full_name": "A B", "password": "password123"}
    )
    assert (
        client.post("/auth/login", data={"username": "a@b.com", "password": "nope"}).status_code
        == 401
    )
    assert (
        client.get("/auth/me", headers={"Authorization": "Bearer not-a-token"}).status_code == 401
    )


def test_password_is_not_stored_in_plain_text(client):
    from app.security import hash_password, verify_password

    hashed = hash_password("password123")
    assert hashed != "password123" and verify_password("password123", hashed)


def test_short_password_fails_validation(client):
    assert (
        client.post(
            "/auth/register", json={"email": "a@b.com", "full_name": "A", "password": "123"}
        ).status_code
        == 422
    )
