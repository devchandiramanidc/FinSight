from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.services import export_service

router = APIRouter()

@router.get("/export/json")
def export_data_json(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generates complete GDPR/DPDP compliant JSON export of all user financial records."""
    data = export_service.export_user_data_json(db, current_user)
    return data

@router.get("/export/csv")
def export_transactions_csv(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Exports transactions as a downloadable CSV file."""
    csv_content = export_service.export_transactions_csv(db, current_user)
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=finsight_transactions.csv"}
    )

@router.delete("/account", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Permanently deletes user account and all cascaded transactions, budgets, and goals."""
    export_service.delete_user_account_cascading(db, current_user)
    return None
