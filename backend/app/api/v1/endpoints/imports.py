import csv
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.import_batch import ImportBatch
from app.schemas.import_batch import (
    ColumnMapping,
    ImportPreviewResponse,
    ImportBatchResponse,
    ImportRollbackResponse
)
from app.services import csv_service

router = APIRouter()

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB limit

@router.post("/inspect", response_model=dict)
async def inspect_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """Uploads CSV temporarily to detect headers and suggest automatic column mappings."""
    if not file.filename.lower().endswith((".csv", ".txt")):
        raise HTTPException(status_code=400, detail="Only CSV or text files are accepted.")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File size exceeds maximum limit of 10MB.")

    text = content.decode("utf-8", errors="replace")
    # Read headers
    stream = io_stream = text.splitlines()
    if not stream:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    reader = csv.reader(stream)
    headers = next(reader, [])
    if not headers:
        raise HTTPException(status_code=400, detail="Could not detect CSV header row.")

    suggested_mapping = csv_service.auto_detect_columns(headers)

    return {
        "filename": file.filename,
        "headers": headers,
        "suggested_mapping": suggested_mapping.model_dump(),
        "total_lines_approx": len(stream)
    }

@router.post("/preview", response_model=ImportPreviewResponse)
async def preview_import(
    file: UploadFile = File(...),
    date_col: str = Form(...),
    description_col: str = Form(...),
    amount_col: Optional[str] = Form(None),
    debit_col: Optional[str] = Form(None),
    credit_col: Optional[str] = Form(None),
    category_col: Optional[str] = Form(None),
    account_col: Optional[str] = Form(None),
    date_format: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Parses uploaded CSV against provided column mapping, validating each row and finding duplicates."""
    content = await file.read()
    text = content.decode("utf-8", errors="replace")

    mapping = ColumnMapping(
        date_col=date_col,
        description_col=description_col,
        amount_col=amount_col or None,
        debit_col=debit_col or None,
        credit_col=credit_col or None,
        category_col=category_col or None,
        account_col=account_col or None
    )

    return csv_service.preview_csv_content(
        content_str=text,
        mapping=mapping,
        user_id=current_user.id,
        db=db,
        date_format=date_format or None
    )

@router.post("/confirm", response_model=ImportBatchResponse, status_code=status.HTTP_201_CREATED)
async def confirm_import(
    file: UploadFile = File(...),
    date_col: str = Form(...),
    description_col: str = Form(...),
    amount_col: Optional[str] = Form(None),
    debit_col: Optional[str] = Form(None),
    credit_col: Optional[str] = Form(None),
    category_col: Optional[str] = Form(None),
    account_col: Optional[str] = Form(None),
    date_format: Optional[str] = Form(None),
    skip_duplicates: bool = Form(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Commits valid transactions from CSV into the database, generating an ImportBatch."""
    content = await file.read()
    text = content.decode("utf-8", errors="replace")

    mapping = ColumnMapping(
        date_col=date_col,
        description_col=description_col,
        amount_col=amount_col or None,
        debit_col=debit_col or None,
        credit_col=credit_col or None,
        category_col=category_col or None,
        account_col=account_col or None
    )

    batch = csv_service.commit_csv_import(
        content_str=text,
        mapping=mapping,
        filename=file.filename,
        user=current_user,
        db=db,
        date_format=date_format or None,
        skip_duplicates=skip_duplicates
    )
    return batch

@router.get("/batches", response_model=List[ImportBatchResponse])
def get_import_batches(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns past import batches for the user."""
    return db.query(ImportBatch).filter(ImportBatch.user_id == current_user.id).order_by(ImportBatch.created_at.desc()).all()

@router.post("/batches/{batch_id}/rollback", response_model=ImportRollbackResponse)
def rollback_batch(
    batch_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Rolls back an imported batch, deleting all associated transactions."""
    success, count, msg = csv_service.rollback_import_batch(batch_id, current_user, db)
    if not success:
        raise HTTPException(status_code=400, detail=msg)
    return ImportRollbackResponse(
        success=True,
        batch_id=batch_id,
        deleted_transactions_count=count,
        message=msg
    )
