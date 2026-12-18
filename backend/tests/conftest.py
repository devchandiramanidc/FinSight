import os
import sys
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import Base, get_db
from app.core.security import hash_password, create_access_token
from app.models.user import User, UserPreferences
from app.services.category_service import seed_system_categories
from app.main import app

TEST_DATABASE_URL = "sqlite:///./test_finsight.db"
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    seed_system_categories(db)
    db.close()
    yield
    Base.metadata.drop_all(bind=test_engine)
    if os.path.exists("./test_finsight.db"):
        try:
            os.remove("./test_finsight.db")
        except Exception:
            pass

@pytest.fixture
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

@pytest.fixture
def test_user(db_session):
    user = db_session.query(User).filter(User.email == "test.user@finsight.ai").first()
    if not user:
        user = User(
            email="test.user@finsight.ai",
            hashed_password=hash_password("SecurePass123!"),
            full_name="Test User",
        )
        db_session.add(user)
        db_session.flush()

        prefs = UserPreferences(
            user_id=user.id,
            currency_code="INR",
            currency_symbol="₹"
        )
        db_session.add(prefs)
        db_session.commit()
        db_session.refresh(user)
    return user

@pytest.fixture
def test_user_token(test_user):
    return create_access_token(test_user.id)

@pytest.fixture
def second_user(db_session):
    user = db_session.query(User).filter(User.email == "second.user@finsight.ai").first()
    if not user:
        user = User(
            email="second.user@finsight.ai",
            hashed_password=hash_password("SecurePass123!"),
            full_name="Second User",
        )
        db_session.add(user)
        db_session.flush()

        prefs = UserPreferences(
            user_id=user.id,
            currency_code="INR",
            currency_symbol="₹"
        )
        db_session.add(prefs)
        db_session.commit()
        db_session.refresh(user)
    return user

@pytest.fixture
def second_user_token(second_user):
    return create_access_token(second_user.id)
