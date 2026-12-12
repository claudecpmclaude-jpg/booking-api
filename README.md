# Booking API

REST API for appointment booking at small businesses (clinics, salons, studios). Owners publish services and opening hours, customers see real availability and book; the API guarantees that **two people can never book overlapping times**, even when they click at the same moment.

> Portfolio project.

![Python](https://img.shields.io/badge/python-3.11+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791) ![tests](https://img.shields.io/badge/tests-16%20passing-brightgreen)

## Highlights

- **JWT authentication** with bcrypt password hashing and two roles (`owner`, `customer`).
- **Availability engine**: free slots are computed from opening hours, open weekdays, service duration and existing bookings (pure functions in `app/availability.py`).
- **No double booking under concurrency**: the booking transaction takes a row lock (`SELECT ... FOR UPDATE`) on the business before checking for overlaps. A test fires 8 parallel requests for the same slot and asserts exactly one `201` and seven `409`s. Without the lock that test fails.
- **Authorization rules**: only owners create businesses and services, only the business owner edits its services, strangers get `404` (not `403`) on other people's appointments so IDs can't be probed.
- **Time zone aware "now"**: appointment times are wall-clock times in the business zone (`TIMEZONE`, default `America/Sao_Paulo`), and every "is this in the future" check uses the current time in that zone, not the server clock.
- **Typed dependencies** with `Annotated` (`DbSession`, `CurrentUser`, `Owner`), so each route's signature says what it needs.
- **Validation** with Pydantic: email format, password length, closing time after opening time, weekday pattern.
- Same test suite runs on **SQLite** (fast, local) and **PostgreSQL** (CI service container).
- Docker image runs as a non-root user; `docker compose up` starts API + database.

## Endpoints

| Method | Path | Who | What |
|---|---|---|---|
| POST | `/auth/register` | anyone | Create an account (`owner` or `customer`) |
| POST | `/auth/login` | anyone | OAuth2 password flow, returns a JWT |
| GET | `/auth/me` | logged in | Current user |
| POST | `/businesses` | owner | Create a business with hours and open days |
| GET | `/businesses?limit=&offset=` | anyone | Paginated list |
| POST | `/businesses/{id}/services` | owner of it | Add a service (duration, price in cents) |
| GET | `/businesses/{id}/services` | anyone | List services |
| GET | `/services/{id}/availability?day=YYYY-MM-DD` | anyone | Free start times |
| POST | `/appointments` | logged in | Book (`409` if taken, `422` if closed) |
| GET | `/appointments` | logged in | Own bookings; owners also see bookings at their businesses |
| POST | `/appointments/{id}/cancel` | customer or owner | Cancel, frees the slot |

Interactive docs at `http://localhost:8000/docs` (OpenAPI).

## Run

```bash
docker compose up --build
```

Or without Docker:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload       # uses SQLite by default; set DATABASE_URL for PostgreSQL
```

Quick tour with curl:

```bash
curl -X POST localhost:8000/auth/register -H "Content-Type: application/json" \
  -d '{"email":"owner@clinic.com","full_name":"Clinic Owner","password":"password123","role":"owner"}'
TOKEN=$(curl -s -X POST localhost:8000/auth/login -d "username=owner@clinic.com&password=password123" | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
curl -X POST localhost:8000/businesses -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"Clínica Sorriso","opens_at":"08:00","closes_at":"18:00","open_weekdays":"123456"}'
```

## Deploy

The repository builds one image (`Dockerfile`) and needs a PostgreSQL database. Any host
that runs a container works: a VPS with Docker Compose, Render, Fly.io or Railway.

1. Create a PostgreSQL database and copy `.env.example` to the host's environment.
2. Set `DATABASE_URL` to that database and `JWT_SECRET` to a long random string
   (`python -c "import secrets; print(secrets.token_urlsafe(48))"`).
3. Start the container. Tables are created on the first start, and the API listens on
   port 8000 (`/docs` shows the interactive documentation).
4. Put it behind HTTPS; most hosts do this for you.

On a VPS the shortest path is `docker compose up -d --build` after editing the
credentials in `docker-compose.yml`.

## Tests

```bash
ruff check . && ruff format --check .                                     # lint
pytest -q                                                                   # SQLite
TEST_DATABASE_URL=postgresql+psycopg://booking:booking@localhost/booking pytest -q   # PostgreSQL
```

## Project layout

```
app/
  main.py           FastAPI app, routers, startup
  models.py         SQLAlchemy 2.0 models (User, Business, Service, Appointment)
  schemas.py        Pydantic request/response models and validation
  security.py       bcrypt + JWT
  deps.py           current_user / require_owner dependencies
  availability.py   slot calculation and overlap logic (no I/O)
  routers/          auth, businesses, appointments
tests/              unit + API tests, concurrency test on PostgreSQL
```

## Next steps

Alembic migrations, refresh tokens, email reminders with a background worker, and per-staff calendars.

## License

MIT
