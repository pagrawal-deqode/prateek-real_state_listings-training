import itertools
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.main import app
from app.database.base import Base
from app.database.session import get_db
from app.database import models
from app.common.enums import (
    UserStatus,
    ListingStatus,
    ListingType,
    PropertyCategory
)
from app.modules.roles.models import Role
from app.modules.users.models import User
from app.modules.properties.models import Property
from app.core.security import hash_password, create_access_token, create_refresh_token
from app.integrations.redis_client import (
    cache_redis,
    rate_limit_redis
)

_user_counter = itertools.count(1)

TEST_DATABASE_URL = settings.TEST_DATABASE_URL

if not TEST_DATABASE_URL:
    raise RuntimeError(
        "TEST_DATABASE_URL is not configured. "
        "Set it in your local .env before running tests."
    )

if "real_estate_listings_test" not in TEST_DATABASE_URL:
    raise RuntimeError(
        "Refusing to run tests: TEST_DATABASE_URL must point "
        "to real_estate_listings_test."
    )


test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


@pytest.fixture(scope="session", autouse=True)
def create_test_tables():
    """
    Create tables once for the test session.

    These operations affect only the dedicated test database.
    """
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture()
def db_session():
    """
    Give each test an isolated transaction.

    Even when application repositories call db.commit(),
    the outer test transaction can still be rolled back.
    """
    connection = test_engine.connect()
    transaction = connection.begin()

    db = TestingSessionLocal(bind=connection)

    try:
        yield db
    finally:
        db.close()

        if transaction.is_active:
            transaction.rollback()

        connection.close()


@pytest.fixture()
def client(db_session):
    """
    Use the isolated test database for API requests.
    """

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture()
def role_factory(db_session):
    """
    Return an existing role or create it in the test database.
    """

    def create_role(title):
        role = (
            db_session.query(Role)
            .filter(Role.title == title)
            .first()
        )

        if role:
            return role

        role = Role(
            title=title,
            description=f"Test role: {title}"
        )

        db_session.add(role)
        db_session.flush()

        return role

    return create_role


@pytest.fixture()
def user_factory(db_session, role_factory):
    def create_user(
        role="Buyer/Tenant",
        email=None,
        phone=None,
        status=UserStatus.ACTIVE
    ):
        number = next(_user_counter)

        role_obj = role_factory(role)

        email = email or f"user{number}@example.com"
        phone = phone or f"{number:010d}"

        user = User(
            first_name="Test",
            middle_name=None,
            last_name="User",
            email=email,
            phone=phone,
            password_hash=hash_password("TestPassword123"),
            role_id=role_obj.id,
            status=status
        )

        db_session.add(user)
        db_session.flush()
        db_session.refresh(user)

        return user

    return create_user


@pytest.fixture()
def token_pair_factory():
    def create_tokens(user):
        access_token, _, _ = create_access_token(user.id)
        refresh_token, _, _ = create_refresh_token(user.id)

        return {
            "access_token": access_token,
            "refresh_token": refresh_token
        }

    return create_tokens


@pytest.fixture()
def auth_headers():
    """
    Generate a valid access token for a test user.
    """

    def create_headers(user):
        access_token, _, _ = create_access_token(user.id)

        return {
            "Authorization": f"Bearer {access_token}"
        }

    return create_headers


@pytest.fixture()
def property_factory(db_session):
    """
    Create test properties with configurable listing status.
    """

    def create_property(
        owner,
        title="2 BHK Apartment in Indore",
        status=ListingStatus.PUBLISHED,
        listing_type=ListingType.SALE
    ):
        property_obj = Property(
            listed_by=owner.id,
            title=title,
            description="A test property listing",
            property_category=PropertyCategory.RESIDENTIAL,
            listing_type=listing_type,
            sale_price=(
                5000000 if listing_type == ListingType.SALE else None
            ),
            rent_amount=(
                15000 if listing_type == ListingType.RENT else None
            ),
            area_sqft=1200,
            bedrooms=2,
            bathrooms=2,
            address="Vijay Nagar",
            city="Indore",
            state="Madhya Pradesh",
            pincode="452010",
            status=status
        )

        db_session.add(property_obj)
        db_session.flush()
        db_session.refresh(property_obj)

        return property_obj

    return create_property


@pytest.fixture(autouse=True)
def clear_redis_test_data():
    cache_redis.flushdb()
    rate_limit_redis.flushdb()

    yield

    cache_redis.flushdb()
    rate_limit_redis.flushdb()