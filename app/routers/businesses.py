from datetime import date, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..availability import free_slots
from ..clock import local_now
from ..deps import DbSession, Owner
from ..models import Appointment, AppointmentStatus, Business, Service
from ..schemas import Availability, BusinessCreate, BusinessOut, ServiceCreate, ServiceOut

router = APIRouter(tags=["businesses"])


def get_business_or_404(db: Session, business_id: int) -> Business:
    business = db.get(Business, business_id)
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")
    return business


@router.post("/businesses", response_model=BusinessOut, status_code=status.HTTP_201_CREATED)
def create_business(data: BusinessCreate, db: DbSession, owner: Owner):
    business = Business(owner_id=owner.id, **data.model_dump())
    db.add(business)
    db.commit()
    return business


@router.get("/businesses", response_model=list[BusinessOut])
def list_businesses(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return db.scalars(select(Business).order_by(Business.id).limit(limit).offset(offset)).all()


@router.post(
    "/businesses/{business_id}/services",
    response_model=ServiceOut,
    status_code=status.HTTP_201_CREATED,
)
def create_service(business_id: int, data: ServiceCreate, db: DbSession, owner: Owner):
    business = get_business_or_404(db, business_id)
    if business.owner_id != owner.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your business")
    service = Service(business_id=business.id, **data.model_dump())
    db.add(service)
    db.commit()
    return service


@router.get("/businesses/{business_id}/services", response_model=list[ServiceOut])
def list_services(business_id: int, db: DbSession):
    get_business_or_404(db, business_id)
    return db.scalars(
        select(Service).where(Service.business_id == business_id).order_by(Service.id)
    ).all()


@router.get("/services/{service_id}/availability", response_model=Availability)
def availability(service_id: int, day: date, db: DbSession):
    service = db.get(Service, service_id)
    if not service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    start = datetime.combine(day, datetime.min.time())
    busy = db.execute(
        select(Appointment.starts_at, Appointment.ends_at).where(
            Appointment.business_id == service.business_id,
            Appointment.status == AppointmentStatus.booked,
            Appointment.starts_at >= start,
            Appointment.starts_at < start + timedelta(days=1),
        )
    ).all()
    slots = free_slots(
        service.business,
        day,
        timedelta(minutes=service.duration_minutes),
        [tuple(b) for b in busy],
        now=local_now(),
    )
    return Availability(service_id=service.id, day=day, slots=slots)
