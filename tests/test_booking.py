from conftest import register_and_login


def test_customer_cannot_create_business(client):
    customer = register_and_login(client, "c@mail.com")
    body = {"name": "X", "opens_at": "08:00", "closes_at": "12:00"}
    assert client.post("/businesses", json=body, headers=customer).status_code == 403


def test_closing_must_be_after_opening(client):
    owner = register_and_login(client, "o@mail.com", role="owner")
    body = {"name": "Bad hours", "opens_at": "12:00", "closes_at": "08:00"}
    assert client.post("/businesses", json=body, headers=owner).status_code == 422


def test_book_and_list(client, setup):
    r = client.post(
        "/appointments",
        json={"service_id": setup["service"]["id"], "starts_at": setup["at"](9)},
        headers=setup["customer"],
    )
    assert r.status_code == 201
    assert r.json()["ends_at"].endswith("10:00:00")
    assert len(client.get("/appointments", headers=setup["customer"]).json()) == 1
    assert (
        len(client.get("/appointments", headers=setup["owner"]).json()) == 1
    )  # owner sees bookings at their business


def test_overlapping_booking_is_rejected(client, setup):
    sid = setup["service"]["id"]
    assert (
        client.post(
            "/appointments",
            json={"service_id": sid, "starts_at": setup["at"](9)},
            headers=setup["customer"],
        ).status_code
        == 201
    )
    other = register_and_login(client, "bob@mail.com")
    r = client.post(
        "/appointments", json={"service_id": sid, "starts_at": setup["at"](9, 30)}, headers=other
    )
    assert r.status_code == 409


def test_outside_opening_hours_is_rejected(client, setup):
    r = client.post(
        "/appointments",
        json={"service_id": setup["service"]["id"], "starts_at": setup["at"](11, 30)},
        headers=setup["customer"],
    )
    assert r.status_code == 422  # 11:30 + 60 min ends after 12:00


def test_availability_reflects_bookings_and_cancellations(client, setup):
    sid = setup["service"]["id"]
    url = f"/services/{sid}/availability?day={setup['monday'].isoformat()}"
    assert (
        len(client.get(url).json()["slots"]) == 7
    )  # 08:00..11:00 every 30 min for a 60 min service
    appt = client.post(
        "/appointments",
        json={"service_id": sid, "starts_at": setup["at"](9)},
        headers=setup["customer"],
    ).json()
    times = [s[11:16] for s in client.get(url).json()["slots"]]
    assert times == ["08:00", "10:00", "10:30", "11:00"]
    client.post(f"/appointments/{appt['id']}/cancel", headers=setup["customer"])
    assert len(client.get(url).json()["slots"]) == 7


def test_strangers_cannot_cancel(client, setup):
    appt = client.post(
        "/appointments",
        json={"service_id": setup["service"]["id"], "starts_at": setup["at"](8)},
        headers=setup["customer"],
    ).json()
    stranger = register_and_login(client, "eve@mail.com")
    assert client.post(f"/appointments/{appt['id']}/cancel", headers=stranger).status_code == 404
