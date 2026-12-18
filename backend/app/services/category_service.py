from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.category import Category
from app.models.user import User

DEFAULT_SYSTEM_CATEGORIES = [
    # Expenses
    {"name": "Groceries", "type": "expense", "color": "#10b981", "icon": "shopping-cart"},
    {"name": "Dining & Restaurants", "type": "expense", "color": "#f59e0b", "icon": "utensils"},
    {"name": "Rent & Housing", "type": "expense", "color": "#ef4444", "icon": "home"},
    {"name": "Utilities & Bills", "type": "expense", "color": "#06b6d4", "icon": "zap"},
    {"name": "Transportation & Fuel", "type": "expense", "color": "#8b5cf6", "icon": "car"},
    {"name": "Shopping & Retail", "type": "expense", "color": "#ec4899", "icon": "shopping-bag"},
    {"name": "Healthcare & Medical", "type": "expense", "color": "#14b8a6", "icon": "activity"},
    {"name": "Entertainment & Leisure", "type": "expense", "color": "#6366f1", "icon": "film"},
    {"name": "Education", "type": "expense", "color": "#3b82f6", "icon": "book-open"},
    {"name": "Personal Care", "type": "expense", "color": "#d946ef", "icon": "smile"},
    {"name": "Travel & Holidays", "type": "expense", "color": "#f97316", "icon": "plane"},
    {"name": "Miscellaneous", "type": "expense", "color": "#64748b", "icon": "help-circle"},
    
    # Income
    {"name": "Salary & Wages", "type": "income", "color": "#22c55e", "icon": "briefcase"},
    {"name": "Freelance & Consulting", "type": "income", "color": "#84cc16", "icon": "laptop"},
    {"name": "Investments & Dividends", "type": "income", "color": "#10b981", "icon": "trending-up"},
    {"name": "Gifts & Grants", "type": "income", "color": "#a855f7", "icon": "gift"},
    {"name": "Other Income", "type": "income", "color": "#059669", "icon": "dollar-sign"},
    
    # Transfers
    {"name": "Account Transfer", "type": "transfer", "color": "#94a3b8", "icon": "repeat"},
    {"name": "Credit Card Payment", "type": "transfer", "color": "#64748b", "icon": "credit-card"},
]

def seed_system_categories(db: Session) -> None:
    """Ensures base system categories are populated in the database."""
    existing_count = db.query(Category).filter(Category.is_system == True).count()
    if existing_count > 0:
        return
    
    for cat_data in DEFAULT_SYSTEM_CATEGORIES:
        category = Category(
            name=cat_data["name"],
            type=cat_data["type"],
            color=cat_data["color"],
            icon=cat_data["icon"],
            is_system=True,
            user_id=None,
        )
        db.add(category)
    db.commit()

def get_user_categories(db: Session, user: User) -> List[Category]:
    """Returns all system categories plus user's custom categories."""
    return db.query(Category).filter(
        (Category.is_system == True) | (Category.user_id == user.id)
    ).order_by(Category.name.asc()).all()

def find_category_by_name(db: Session, name: str, user: User) -> Optional[Category]:
    """Finds a matching category by name case-insensitively."""
    name_clean = name.strip().lower()
    return db.query(Category).filter(
        ((Category.is_system == True) | (Category.user_id == user.id)) &
        (Category.name.ilike(f"%{name_clean}%"))
    ).first()
