import pytest
import io
from fastapi import status

def test_csv_import_and_rollback_flow(client, test_user_token):
    headers = {"Authorization": f"Bearer {test_user_token}"}

    csv_data = (
        "Date,Description,Amount,Type\n"
        "2026-08-01,Office Salary,80000,credit\n"
        "2026-08-02,Apartment Rent,25000,debit\n"
        "2026-08-03,Supermarket Food,3200,debit\n"
    )

    # 1. Inspect CSV
    inspect_res = client.post(
        "/api/v1/imports/inspect",
        headers=headers,
        files={"file": ("test_statement.csv", io.BytesIO(csv_data.encode("utf-8")), "text/csv")}
    )
    assert inspect_res.status_code == status.HTTP_200_OK
    assert inspect_res.json()["headers"] == ["Date", "Description", "Amount", "Type"]

    # 2. Preview CSV
    preview_res = client.post(
        "/api/v1/imports/preview",
        headers=headers,
        files={"file": ("test_statement.csv", io.BytesIO(csv_data.encode("utf-8")), "text/csv")},
        data={"date_col": "Date", "description_col": "Description", "amount_col": "Amount"}
    )
    assert preview_res.status_code == status.HTTP_200_OK
    p_data = preview_res.json()
    assert p_data["total_rows"] == 3
    assert p_data["valid_rows_count"] == 3

    # 3. Confirm Import
    confirm_res = client.post(
        "/api/v1/imports/confirm",
        headers=headers,
        files={"file": ("test_statement.csv", io.BytesIO(csv_data.encode("utf-8")), "text/csv")},
        data={"date_col": "Date", "description_col": "Description", "amount_col": "Amount", "skip_duplicates": "true"}
    )
    assert confirm_res.status_code == status.HTTP_201_CREATED
    batch_data = confirm_res.json()
    batch_id = batch_data["id"]
    assert batch_data["accepted_count"] == 3

    # 4. Verify transactions exist in user list
    txns_res = client.get("/api/v1/transactions/?search=Apartment+Rent", headers=headers)
    assert txns_res.json()["total"] >= 1

    # 5. Rollback batch
    rb_res = client.post(f"/api/v1/imports/batches/{batch_id}/rollback", headers=headers)
    assert rb_res.status_code == status.HTTP_200_OK
    assert rb_res.json()["success"] is True
    assert rb_res.json()["deleted_transactions_count"] == 3

    # 6. Verify rolled back
    verify_res = client.get("/api/v1/transactions/?search=Apartment+Rent", headers=headers)
    assert verify_res.json()["total"] == 0
