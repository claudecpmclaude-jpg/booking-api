from contextlib import asynccontextmanager

from fastapi import FastAPI

from .db import Base, engine
from .routers import appointments, auth, businesses


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # in a bigger project: Alembic migrations
    yield


app = FastAPI(
    title="Booking API",
    description="Appointment booking for small businesses: auth, services, availability, bookings.",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(auth.router)
app.include_router(businesses.router)
app.include_router(appointments.router)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
