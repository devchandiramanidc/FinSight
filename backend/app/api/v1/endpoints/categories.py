from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryResponse
from app.services import category_service

router = APIRouter()

@router.get("/", response_model=List[CategoryResponse])
def list_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns available categories for the user (system + custom)."""
    return category_service.get_user_categories(db, current_user)

@router.post("/", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_custom_category(
    cat_in: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Creates a custom category for the user."""
    # Check if duplicate name exists
    existing = category_service.find_category_by_name(db, cat_in.name, current_user)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A category named '{cat_in.name}' already exists."
        )

    cat = Category(
        user_id=current_user.id,
        name=cat_in.name.strip(),
        type=cat_in.type,
        color=cat_in.color,
        icon=cat_in.icon,
        is_system=False
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat
