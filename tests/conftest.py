import os
import sys
from datetime import date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.db import Base, get_db, make_engine  # noqa: E402
from app.main import app  # noqa: E402

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite://")
IS_POSTGRES = TEST_DATABASE_URL.startswith("postgresql")


@pytest.fixture
def engine():
    """In-memory SQLite by default; set TEST_DATABASE_URL to run the same tests on PostgreSQL."""
    engine = make_engine(TEST_DATABASE_URL)
    if not IS_POSTGRES:
        engine.pool = StaticPool(engine.pool._creator)  # one shared in-memory DB
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(engine):
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)

    def override_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def register_and_login(client, email, role="customer"):
    client.post(
        "/auth/register",
        json={"email": email, "full_name": "Test User", "password": "password123", "role": role},
    )
    token = client.post("/auth/login", data={"username": email, "password": "password123"}).json()[
        "access_token"
    ]
    return {"Authorization": f"Bearer {token}"}


def next_weekday(weekday: int) -> date:
    """Next date (after today) with the given ISO weekday."""
    d = date.today() + timedelta(days=1)
    while d.isoweekday() != weekday:
        d += timedelta(days=1)
    return d


@pytest.fixture
def setup(client):
    owner = register_and_login(client, "owner@clinic.com", role="owner")
    business = client.post(
        "/businesses",
        json={
            "name": "Clínica Sorriso",
            "opens_at": "08:00",
            "closes_at": "12:00",
            "open_weekdays": "12345",
        },
        headers=owner,
    ).json()
    service = client.post(
        f"/businesses/{business['id']}/services",
        json={"name": "Limpeza", "duration_minutes": 60, "price_cents": 15000},
        headers=owner,
    ).json()
    customer = register_and_login(client, "ana@mail.com")
    monday = next_weekday(1)
    return {
        "owner": owner,
        "customer": customer,
        "business": business,
        "service": service,
        "monday": monday,
        "at": lambda h, m=0: (
            datetime.combine(monday, datetime.min.time()).replace(hour=h, minute=m).isoformat()
        ),
    }
