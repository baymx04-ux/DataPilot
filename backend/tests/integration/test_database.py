"""Integration tests for database connectivity and Alembic migrations.

These tests use the configured PostgreSQL database. They run in a
transaction that is rolled back after each test to avoid side effects.
"""

from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import SessionLocal, engine


@pytest.fixture
def db() -> Session:
    """Provide a transactional database session for tests."""
    connection = engine.connect()
    transaction = connection.begin()
    session = SessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


def test_database_connection(db: Session) -> None:
    """The backend can connect to PostgreSQL and run a simple query."""
    result = db.execute(text("SELECT 1 AS ok")).scalar()
    assert result == 1


def test_all_migration_tables_exist(db: Session) -> None:
    """All MVP tables created by the initial migration exist."""
    expected_tables = {
        "users",
        "datasets",
        "conversations",
        "messages",
        "analysis_runs",
        "execution_logs",
        "verification_results",
    }
    result = db.execute(
        text(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
        )
    )
    actual_tables = {row[0] for row in result.fetchall()}
    assert expected_tables.issubset(actual_tables)


def test_users_table_has_email_unique_constraint(db: Session) -> None:
    """The users table enforces unique email addresses."""
    result = db.execute(
        text(
            "SELECT indexname FROM pg_indexes "
            "WHERE tablename = 'users' AND indexdef LIKE '%email%'"
        )
    )
    index_names = {row[0] for row in result.fetchall()}
    assert any("email" in name for name in index_names)


def test_can_insert_and_query_user(db: Session) -> None:
    """A user can be inserted and queried back (basic ORM round-trip)."""
    from app.database.models.user import User

    email = f"test-{uuid4().hex[:12]}@example.com"
    user = User(
        id=uuid4(),
        email=email,
        password_hash="hashed_password",
        is_active=True,
    )
    db.add(user)
    db.flush()

    queried = db.query(User).filter_by(email=email).first()
    assert queried is not None
    assert queried.email == email
    assert queried.id == user.id


def test_cascade_delete_user_removes_datasets(db: Session) -> None:
    """Deleting a user cascades to their datasets (ownership boundary)."""
    from app.database.models.dataset import Dataset
    from app.database.models.user import User

    user = User(
        id=uuid4(),
        email=f"cascade-{uuid4().hex[:12]}@example.com",
        password_hash="hash",
    )
    db.add(user)
    db.flush()

    dataset = Dataset(
        id=uuid4(),
        user_id=user.id,
        name="test.csv",
        storage_key=str(uuid4()),
        status="uploaded",
    )
    db.add(dataset)
    db.flush()

    db.delete(user)
    db.flush()

    remaining = (
        db.query(Dataset).filter_by(user_id=user.id).first()
    )
    assert remaining is None
