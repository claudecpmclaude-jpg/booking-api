"""Two customers try to book the same time at the same moment: exactly one must win.

Needs a real PostgreSQL (row locks); skipped on SQLite.
Run with: TEST_DATABASE_URL=postgresql+psycopg://booking@localhost/booking pytest
"""

from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import IS_POSTGRES, register_and_login

pytestmark = pytest.mark.skipif(not IS_POSTGRES, reason="row locking needs PostgreSQL")


def test_only_one_of_parallel_bookings_succeeds(client, setup):
    customers = [register_and_login(client, f"c{i}@mail.com") for i in range(8)]
    body = {"service_id": setup["service"]["id"], "starts_at": setup["at"](10)}

    def attempt(headers):
        return client.post("/appointments", json=body, headers=headers).status_code

    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(pool.map(attempt, customers))
    assert codes.count(201) == 1
    assert codes.count(409) == 7
