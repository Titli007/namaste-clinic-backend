"""Database tables.

Times are clinic local time (IST) without a timezone, hence NaiveDatetime.
"""

from datetime import date, datetime, time
from enum import Enum
from typing import Optional

from pydantic import NaiveDatetime
from sqlmodel import Field, SQLModel


class AppointmentStatus(str, Enum):
    scheduled = "scheduled"
    completed = "completed"
    cancelled = "cancelled"
    no_show = "no_show"


class AppointmentKind(str, Enum):
    consultation = "consultation"
    follow_up = "follow_up"


class BookingSource(str, Enum):
    dashboard = "dashboard"
    voice = "voice"


class Doctor(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    speciality: str = Field(index=True)
    phone: str = ""
    active: bool = True


class DoctorSchedule(SQLModel, table=True):
    """A weekly working block, e.g. Monday 09:00-13:00 in 15-minute slots."""

    id: Optional[int] = Field(default=None, primary_key=True)
    doctor_id: int = Field(foreign_key="doctor.id", index=True)
    weekday: int  # 0 = Monday ... 6 = Sunday
    start_time: time
    end_time: time
    slot_minutes: int = 30


class DoctorLeave(SQLModel, table=True):
    """A day the doctor is not available."""

    id: Optional[int] = Field(default=None, primary_key=True)
    doctor_id: int = Field(foreign_key="doctor.id", index=True)
    day: date = Field(index=True)
    reason: str = ""


class Patient(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    phone: str = Field(index=True, unique=True)  # 10 digits, used to identify callers
    age: Optional[int] = None
    gender: str = ""
    notes: str = ""
    created_at: NaiveDatetime = Field(default_factory=datetime.now)


class Appointment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    patient_id: int = Field(foreign_key="patient.id", index=True)
    doctor_id: int = Field(foreign_key="doctor.id", index=True)
    start: NaiveDatetime = Field(index=True)  # clinic local time (IST)
    end: NaiveDatetime
    status: AppointmentStatus = AppointmentStatus.scheduled
    kind: AppointmentKind = AppointmentKind.consultation
    reason: str = ""
    follow_up_of: Optional[int] = Field(default=None, foreign_key="appointment.id")
    source: BookingSource = BookingSource.dashboard
    created_at: NaiveDatetime = Field(default_factory=datetime.now)
