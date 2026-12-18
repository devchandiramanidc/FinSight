import os
import sys
from datetime import date
from decimal import Decimal

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal, Base, engine
from app.core.security import hash_password
from app.models.user import User, UserPreferences
from app.models.budget import Budget
from app.models.savings_goal import SavingsGoal
from app.models.category import Category
from app.services.category_service import seed_system_categories
from app.services.csv_service import commit_csv_import, ColumnMapping
from app.services.recurring_service import detect_recurring_transactions

def seed_database():
    print("=== Initializing FinSight AI Database Tables ===")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        print("1. Seeding system categories...")
        seed_system_categories(db)

        demo_email = "alex.demo@finsight.ai"
        user = db.query(User).filter(User.email == demo_email).first()
        if not user:
            print("2. Creating demo user alex.demo@finsight.ai...")
            user = User(
                email=demo_email,
                hashed_password=hash_password("password123"),
                full_name="Alex Mercer",
            )
            db.add(user)
            db.flush()

            prefs = UserPreferences(
                user_id=user.id,
                currency_code="INR",
                currency_symbol="₹",
                date_format="DD/MM/YYYY",
                theme="dark",
                anomaly_sensitivity="medium"
            )
            db.add(prefs)
            db.commit()
            db.refresh(user)
            print("   Demo user created with ID:", user.id)
        else:
            print("   Demo user already exists.")

        # Import synthetic statement
        csv_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "synthetic_statement.csv")
        if os.path.exists(csv_path):
            print("3. Ingesting synthetic CSV transactions...")
            with open(csv_path, "r", encoding="utf-8") as f:
                content = f.read()

            mapping = ColumnMapping(
                date_col="Date",
                description_col="Description",
                amount_col="Amount",
                debit_col=None,
                credit_col=None,
                category_col="Category",
                account_col="Account"
            )
            batch = commit_csv_import(
                content_str=content,
                mapping=mapping,
                filename="synthetic_statement.csv",
                user=user,
                db=db,
                skip_duplicates=True
            )
            print(f"   Batch imported: {batch.accepted_count} transactions accepted, {batch.duplicate_count} skipped duplicates.")

        # Seed budgets for current month
        print("4. Seeding category budgets...")
        today = date.today()
        all_cats = {c.name.lower(): c.id for c in db.query(Category).all()}

        budget_configs = [
            ("Groceries", Decimal("10000.00"), 80),
            ("Dining & Restaurants", Decimal("5000.00"), 80),
            ("Rent & Housing", Decimal("30000.00"), 90),
            ("Utilities & Bills", Decimal("6000.00"), 80),
            ("Transportation & Fuel", Decimal("5000.00"), 80),
            ("Entertainment & Leisure", Decimal("2000.00"), 75),
        ]

        for cat_name, limit, threshold in budget_configs:
            cat_id = all_cats.get(cat_name.lower())
            if cat_id:
                existing_b = db.query(Budget).filter(
                    Budget.user_id == user.id,
                    Budget.category_id == cat_id,
                    Budget.period_month == today.month,
                    Budget.period_year == today.year
                ).first()
                if not existing_b:
                    b = Budget(
                        user_id=user.id,
                        category_id=cat_id,
                        period_month=today.month,
                        period_year=today.year,
                        amount_limit=limit,
                        alert_threshold_pct=threshold
                    )
                    db.add(b)
        db.commit()

        # Seed savings goals
        print("5. Seeding savings goals...")
        goal_configs = [
            ("Emergency Reserve", Decimal("300000.00"), Decimal("125000.00"), date(2027, 6, 30), Decimal("15000.00")),
            ("New MacBook Pro M4", Decimal("180000.00"), Decimal("95000.00"), date(2027, 3, 31), Decimal("12000.00")),
            ("Japan Holiday Trip", Decimal("250000.00"), Decimal("60000.00"), date(2027, 10, 15), Decimal("10000.00")),
        ]
        for name, target, curr, target_dt, contrib in goal_configs:
            existing_g = db.query(SavingsGoal).filter(SavingsGoal.user_id == user.id, SavingsGoal.name == name).first()
            if not existing_g:
                g = SavingsGoal(
                    user_id=user.id,
                    name=name,
                    target_amount=target,
                    current_amount=curr,
                    target_date=target_dt,
                    monthly_contribution=contrib
                )
                db.add(g)
        db.commit()

        # Detect recurring transactions
        print("6. Analyzing and detecting recurring items...")
        recurring_items = detect_recurring_transactions(db, user)
        print(f"   Detected {len(recurring_items)} recurring subscriptions / bills.")

        print("=== Database Seeding Completed Successfully! ===")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
