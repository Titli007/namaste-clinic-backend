"""Request and response shapes for the dashboard API."""

from datetime import date, datetime, time
from typing import Optional

from pydantic import BaseModel, Field

from dashboard.models import AppointmentKind, AppointmentStatus, BookingSource


# ---------- Doctors ----------
class DoctorCreate(BaseModel):
    name: str
    speciality: str
    phone: str = ""


class DoctorUpdate(BaseModel):
    name: Optional[str] = None
    speciality: Optional[str] = None
    phone: Optional[str] = None
    active: Optional[bool] = None


class ScheduleBlock(BaseModel):
    weekday: int = Field(ge=0, le=6, description="0 = Monday ... 6 = Sunday")
    start_time: time
    end_time: time
    slot_minutes: int = Field(default=30, ge=5, le=240)


class LeaveCreate(BaseModel):
    day: date
    reason: str = ""


class LeaveRead(BaseModel):
    id: int
    day: date
    reason: str


class DoctorRead(BaseModel):
    id: int
    name: str
    speciality: str
    phone: str
    active: bool
    schedule: list[ScheduleBlock]
    leaves: list[LeaveRead]


# ---------- Availability ----------
class Slot(BaseModel):
    start: datetime
    end: datetime


class DoctorSummary(BaseModel):
    id: int
    name: str
    speciality: str


class DoctorAvailability(BaseModel):
    doctor: DoctorSummary
    day: date
    on_leave: bool
    working_hours: list[str]  # e.g. ["09:00-13:00", "17:00-20:00"]
    slots: list[Slot]  # free slots only


# ---------- Patients ----------
class PatientCreate(BaseModel):
    name: str
    phone: str
    age: Optional[int] = None
    gender: str = ""
    notes: str = ""


class PatientUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    notes: Optional[str] = None


class PatientSummary(BaseModel):
    id: int
    name: str
    phone: str


class PatientRead(BaseModel):
    id: int
    name: str
    phone: str
    age: Optional[int]
    gender: str
    notes: str
    created_at: datetime
    last_visit: Optional[datetime] = None
    next_appointment: Optional[datetime] = None


# ---------- Appointments ----------
class AppointmentCreate(BaseModel):
    doctor_id: int
    start: datetime
    # Either an existing patient...
    patient_id: Optional[int] = None
    # ...or name + phone (finds the patient by phone, or registers them)
    patient_name: Optional[str] = None
    patient_phone: Optional[str] = None
    kind: AppointmentKind = AppointmentKind.consultation
    reason: str = ""
    follow_up_of: Optional[int] = None


class AppointmentReschedule(BaseModel):
    start: datetime
    doctor_id: Optional[int] = None  # optionally move to another doctor


class AppointmentRead(BaseModel):
    id: int
    start: datetime
    end: datetime
    status: AppointmentStatus
    kind: AppointmentKind
    reason: str
    source: BookingSource
    follow_up_of: Optional[int]
    created_at: datetime
    patient: PatientSummary
    doctor: DoctorSummary


class PatientDetail(PatientRead):
    appointments: list[AppointmentRead]
