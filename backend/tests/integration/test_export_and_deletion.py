import pytest
from fastapi import status

def test_data_export_and_account_deletion(client):
    # 1. Register a temporary user
    reg = client.post("/api/v1/auth/register", json={
        "email": "delete.me@finsight.ai",
        "password": "Password123!",
        "full_name": "Ephemeral User"
    })
    assert reg.status_code == status.HTTP_201_CREATED
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Add sample transaction
    client.post("/api/v1/transactions/", headers=headers, json={
        "date": "2026-09-10",
        "amount": 1200.00,
        "type": "debit",
        "description": "Ephemeral Coffee",
    })

    # 3. Test Export JSON
    exp_json = client.get("/api/v1/settings/export/json", headers=headers)
    assert exp_json.status_code == status.HTTP_200_OK
    data = exp_json.json()
    assert data["user_profile"]["email"] == "delete.me@finsight.ai"
    assert data["transactions_count"] == 1

    # 4. Test Export CSV
    exp_csv = client.get("/api/v1/settings/export/csv", headers=headers)
    assert exp_csv.status_code == status.HTTP_200_OK
    assert "Ephemeral Coffee" in exp_csv.text

    # 5. Delete Account
    del_acc = client.delete("/api/v1/settings/account", headers=headers)
    assert del_acc.status_code == status.HTTP_204_NO_CONTENT

    # 6. Verify cannot login or query /me
    login_after = client.post("/api/v1/auth/login/json", json={
        "email": "delete.me@finsight.ai",
        "password": "Password123!"
    })
    assert login_after.status_code == status.HTTP_401_UNAUTHORIZED
