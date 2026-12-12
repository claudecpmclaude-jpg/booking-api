from datetime import timedelta

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import or_, select

from ..availability import fits_opening_hours
from ..clock import local_now
from ..deps import CurrentUser, DbSession
from ..models import Appointment, AppointmentStatus, Business, Role, Service
from ..schemas import AppointmentCreate, AppointmentOut

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.post("", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def book(data: AppointmentCreate, db: DbSession, user: CurrentUser):
    service = db.get(Service, data.service_id)
    if not service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    start = data.starts_at.replace(tzinfo=None, second=0, microsecond=0)
    end = start + timedelta(minutes=service.duration_minutes)
    if start <= local_now():
        raise HTTPException(status_code=422, detail="Time must be in the future")
    if not fits_opening_hours(service.business, start, end):
        raise HTTPException(status_code=422, detail="Outside opening hours")

    # Lock the business row (SELECT ... FOR UPDATE on Postgres) so two requests
    # can't book overlapping times at the same moment.
    db.execute(select(Business).where(Business.id == service.business_id).with_for_update())
    clash = db.scalar(
        select(Appointment.id).where(
            Appointment.business_id == service.business_id,
            Appointment.status == AppointmentStatus.booked,
            Appointment.starts_at < end,
            Appointment.ends_at > start,
        )
    )
    if clash:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="That time is already taken"
        )

    appointment = Appointment(
        service_id=service.id,
        business_id=service.business_id,
        customer_id=user.id,
        starts_at=start,
        ends_at=end,
    )
    db.add(appointment)
    db.commit()
    return appointment


@router.get("", response_model=list[AppointmentOut])
def my_appointments(db: DbSession, user: CurrentUser):
    """Customers see their own appointments; owners also see the ones at their businesses."""
    query = select(Appointment).order_by(Appointment.starts_at)
    if user.role == Role.owner:
        owned = select(Business.id).where(Business.owner_id == user.id)
        query = query.where(
            or_(Appointment.customer_id == user.id, Appointment.business_id.in_(owned))
        )
    else:
        query = query.where(Appointment.customer_id == user.id)
    return db.scalars(query).all()


@router.post("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel(appointment_id: int, db: DbSession, user: CurrentUser):
    appointment = db.get(Appointment, appointment_id)
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    business = db.get(Business, appointment.business_id)
    if user.id not in (appointment.customer_id, business.owner_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    appointment.status = AppointmentStatus.cancelled
    db.commit()
    return appointment
