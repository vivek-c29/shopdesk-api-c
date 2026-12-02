from datetime import datetime, timedelta, timezone

import pytest

from shopdesk import auth, catalog, db
from shopdesk.service import ShopService

START = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)


class FakeClock:
    def __init__(self, start: datetime):
        self.current = start

    def __call__(self) -> datetime:
        return self.current

    def advance(self, **kwargs) -> None:
        self.current += timedelta(**kwargs)


@pytest.fixture
def conn():
    connection = db.connect(":memory:")
    yield connection
    connection.close()


@pytest.fixture
def clock():
    return FakeClock(START)


@pytest.fixture
def service(conn, clock):
    return ShopService(conn, now=clock)


def make_token(conn, clock, email, name, role="customer"):
    user = auth.create_user(conn, email, name, role, now=clock())
    token = auth.issue_token(conn, user.id, now=clock())
    conn.commit()
    return token


@pytest.fixture
def staff_token(conn, clock):
    return make_token(conn, clock, "sam@shop.example", "Sam", role="staff")


@pytest.fixture
def alice_token(conn, clock):
    return make_token(conn, clock, "alice@example.com", "Alice")


@pytest.fixture
def bob_token(conn, clock):
    return make_token(conn, clock, "bob@example.com", "Bob")


@pytest.fixture
def products(conn):
    items = {
        "mug": catalog.create_product(conn, "MUG-01", "Enamel mug", 1200, stock=10),
        "tee": catalog.create_product(conn, "TEE-02", "Logo t-shirt", 2500, stock=5),
        "cap": catalog.create_product(conn, "CAP-03", "Canvas cap", 1800, stock=3),
    }
    conn.commit()
    return items
