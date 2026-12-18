from typing import Optional
from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.transaction import (
    TransactionCreate,
    TransactionUpdate,
    TransactionResponse,
    PaginatedTransactions
)
from app.services import transaction_service

router = APIRouter()

@router.get("/", response_model=PaginatedTransactions)
def list_transactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    category_id: Optional[str] = None,
    txn_type: Optional[str] = Query(None, pattern="^(debit|credit)$"),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    min_amount: Optional[Decimal] = None,
    max_amount: Optional[Decimal] = None,
    sort_by: str = Query("date", pattern="^(date|amount|description)$"),
    sort_desc: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Lists transactions with multi-criteria filtering, search, and pagination."""
    items, total = transaction_service.get_transactions_paginated(
        db=db,
        user=current_user,
        page=page,
        page_size=page_size,
        search=search,
        category_id=category_id,
        txn_type=txn_type,
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount,
        max_amount=max_amount,
        sort_by=sort_by,
        sort_desc=sort_desc
    )
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1
    return PaginatedTransactions(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )

@router.post("/", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
def create_transaction(
    txn_in: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Creates a manual transaction."""
    return transaction_service.create_manual_transaction(db, current_user, txn_in)

@router.patch("/{txn_id}", response_model=TransactionResponse)
def update_transaction(
    txn_id: str,
    txn_in: TransactionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Updates a transaction owned by the current user."""
    updated = transaction_service.update_transaction(db, current_user, txn_id, txn_in)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return updated

@router.delete("/{txn_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    txn_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Deletes a transaction owned by the current user."""
    success = transaction_service.delete_transaction(db, current_user, txn_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return None
