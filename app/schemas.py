from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from .models import AppointmentStatus, Role


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=72)
    role: Role = Role.customer


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    full_name: str
    role: Role


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class BusinessCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    opens_at: time
    closes_at: time
    open_weekdays: str = Field(default="12345", pattern=r"^[1-7]{1,7}$")

    @model_validator(mode="after")
    def check_hours(self):
        if self.closes_at <= self.opens_at:
            raise ValueError("closes_at must be after opens_at")
        return self


class BusinessOut(BusinessCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    owner_id: int


class ServiceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    duration_minutes: int = Field(gt=0, le=480)
    price_cents: int = Field(ge=0)


class ServiceOut(ServiceCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    business_id: int


class AppointmentCreate(BaseModel):
    service_id: int
    starts_at: datetime


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    service_id: int
    business_id: int
    customer_id: int
    starts_at: datetime
    ends_at: datetime
    status: AppointmentStatus


class Availability(BaseModel):
    service_id: int
    day: date
    slots: list[datetime]
