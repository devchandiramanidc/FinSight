import pytest
from fastapi import status

def test_transaction_crud_and_filtering(client, test_user_token):
    headers = {"Authorization": f"Bearer {test_user_token}"}

    # 1. Create transaction
    create_res = client.post("/api/v1/transactions/", headers=headers, json={
        "date": "2026-08-15",
        "amount": 2500.50,
        "type": "debit",
        "description": "Reliance Smart Groceries",
        "account_name": "ICICI Card",
        "notes": "Weekly household purchases"
    })
    assert create_res.status_code == status.HTTP_201_CREATED
    txn_id = create_res.json()["id"]
    assert create_res.json()["description"] == "Reliance Smart Groceries"

    # 2. Get list and filter by search
    list_res = client.get("/api/v1/transactions/?search=Reliance", headers=headers)
    assert list_res.status_code == status.HTTP_200_OK
    assert list_res.json()["total"] >= 1
    assert any(item["id"] == txn_id for item in list_res.json()["items"])

    # 3. Update transaction
    update_res = client.patch(f"/api/v1/transactions/{txn_id}", headers=headers, json={
        "amount": 2700.00,
        "notes": "Updated note"
    })
    assert update_res.status_code == status.HTTP_200_OK
    assert float(update_res.json()["amount"]) == 2700.00

    # 4. Delete transaction
    del_res = client.delete(f"/api/v1/transactions/{txn_id}", headers=headers)
    assert del_res.status_code == status.HTTP_204_NO_CONTENT

    # 5. Verify deleted
    verify_res = client.get(f"/api/v1/transactions/?search=Reliance", headers=headers)
    assert not any(item["id"] == txn_id for item in verify_res.json()["items"])
