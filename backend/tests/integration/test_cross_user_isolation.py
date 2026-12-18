import pytest
from fastapi import status

def test_cross_user_isolation_strictly_enforced(client, test_user_token, second_user_token):
    headers_user_a = {"Authorization": f"Bearer {test_user_token}"}
    headers_user_b = {"Authorization": f"Bearer {second_user_token}"}

    # 1. User A creates private transaction
    create_res = client.post("/api/v1/transactions/", headers=headers_user_a, json={
        "date": "2026-09-01",
        "amount": 99999.00,
        "type": "debit",
        "description": "User A Highly Confidential Expense",
    })
    assert create_res.status_code == status.HTTP_201_CREATED
    txn_id = create_res.json()["id"]

    # 2. User B tries to read User A's transaction in search -> must NOT see it
    b_list = client.get("/api/v1/transactions/?search=Confidential", headers=headers_user_b)
    assert b_list.status_code == status.HTTP_200_OK
    assert b_list.json()["total"] == 0

    # 3. User B tries to update User A's transaction -> must fail with 404
    b_patch = client.patch(f"/api/v1/transactions/{txn_id}", headers=headers_user_b, json={
        "description": "Hacked by User B"
    })
    assert b_patch.status_code == status.HTTP_404_NOT_FOUND

    # 4. User B tries to delete User A's transaction -> must fail with 404
    b_delete = client.delete(f"/api/v1/transactions/{txn_id}", headers=headers_user_b)
    assert b_delete.status_code == status.HTTP_404_NOT_FOUND

    # 5. User A can still retrieve it safely
    a_list = client.get(f"/api/v1/transactions/?search=Confidential", headers=headers_user_a)
    assert a_list.json()["total"] == 1
    assert a_list.json()["items"][0]["description"] == "User A Highly Confidential Expense"
