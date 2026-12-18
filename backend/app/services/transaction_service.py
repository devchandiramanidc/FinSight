from typing import Optional, List, Tuple
from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, asc, or_
from app.models.user import User
from app.models.transaction import Transaction
from app.models.category import Category
from app.schemas.transaction import TransactionCreate, TransactionUpdate
from app.services.csv_service import compute_content_hash

def get_transactions_paginated(
    db: Session,
    user: User,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    category_id: Optional[str] = None,
    txn_type: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    min_amount: Optional[Decimal] = None,
    max_amount: Optional[Decimal] = None,
    sort_by: str = "date",
    sort_desc: bool = True
) -> Tuple[List[Transaction], int]:
    """Queries user transactions with multi-criteria filtering, search, and pagination."""
    query = db.query(Transaction).options(joinedload(Transaction.category)).filter(Transaction.user_id == user.id)

    if search:
        search_pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Transaction.description.ilike(search_pattern),
                Transaction.raw_description.ilike(search_pattern),
                Transaction.account_name.ilike(search_pattern),
                Transaction.notes.ilike(search_pattern)
            )
        )

    if category_id:
        query = query.filter(Transaction.category_id == category_id)

    if txn_type:
        query = query.filter(Transaction.type == txn_type)

    if start_date:
        query = query.filter(Transaction.date >= start_date)

    if end_date:
        query = query.filter(Transaction.date <= end_date)

    if min_amount is not None:
        query = query.filter(Transaction.amount >= min_amount)

    if max_amount is not None:
        query = query.filter(Transaction.amount <= max_amount)

    total = query.count()

    # Sort
    col = getattr(Transaction, sort_by, Transaction.date)
    query = query.order_by(desc(col) if sort_desc else asc(col))

    offset = (page - 1) * page_size
    items = query.offset(offset).limit(page_size).all()
    return items, total

def create_manual_transaction(db: Session, user: User, data: TransactionCreate) -> Transaction:
    """Creates a new manual transaction."""
    content_hash = compute_content_hash(user.id, data.date, data.amount, data.type, data.description)
    txn = Transaction(
        user_id=user.id,
        date=data.date,
        amount=data.amount,
        type=data.type,
        description=data.description,
        raw_description=data.raw_description or data.description,
        category_id=data.category_id,
        category_confirmed=data.category_confirmed,
        account_name=data.account_name or "Primary Account",
        notes=data.notes,
        content_hash=content_hash,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn

def update_transaction(db: Session, user: User, txn_id: str, data: TransactionUpdate) -> Optional[Transaction]:
    """Updates an existing transaction owned by the user."""
    txn = db.query(Transaction).filter(Transaction.id == txn_id, Transaction.user_id == user.id).first()
    if not txn:
        return None

    update_dict = data.model_dump(exclude_unset=True)
    for field, val in update_dict.items():
        setattr(txn, field, val)

    # Recompute content hash if fundamental fields changed
    if any(k in update_dict for k in ["date", "amount", "type", "description"]):
        txn.content_hash = compute_content_hash(user.id, txn.date, txn.amount, txn.type, txn.description)

    db.commit()
    db.refresh(txn)
    return txn

def delete_transaction(db: Session, user: User, txn_id: str) -> bool:
    """Deletes a transaction owned by the user."""
    txn = db.query(Transaction).filter(Transaction.id == txn_id, Transaction.user_id == user.id).first()
    if not txn:
        return False
    db.delete(txn)
    db.commit()
    return True
