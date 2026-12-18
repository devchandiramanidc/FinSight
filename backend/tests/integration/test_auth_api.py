import pytest
from fastapi import status

def test_user_registration_and_login(client):
    email = "newuser@finsight.ai"
    password = "SuperPassword123!"

    # 1. Register
    reg_res = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "New Investor"
    })
    assert reg_res.status_code == status.HTTP_201_CREATED
    data = reg_res.json()
    assert "access_token" in data
    assert data["user"]["email"] == email

    # 2. Duplicate registration rejected
    dup_res = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Another Name"
    })
    assert dup_res.status_code == status.HTTP_400_BAD_REQUEST

    # 3. Login
    login_res = client.post("/api/v1/auth/login/json", json={
        "email": email,
        "password": password
    })
    assert login_res.status_code == status.HTTP_200_OK
    token = login_res.json()["access_token"]

    # 4. Access /me
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == status.HTTP_200_OK
    assert me_res.json()["email"] == email
    assert me_res.json()["preferences"]["currency_code"] == "INR"

def test_login_invalid_password(client):
    res = client.post("/api/v1/auth/login/json", json={
        "email": "test.user@finsight.ai",
        "password": "wrong_password"
    })
    assert res.status_code == status.HTTP_401_UNAUTHORIZED
