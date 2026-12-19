"""Doctors, their weekly schedules and leave days."""

from datetime import date

from sqlmodel import Session, col, delete, select

from dashboard.errors import ClinicError, NotFound
from dashboard.models import Doctor, DoctorLeave, DoctorSchedule
from dashboard.schemas import (
    DoctorCreate,
    DoctorRead,
    DoctorSummary,
    DoctorUpdate,
    LeaveCreate,
    LeaveRead,
    ScheduleBlock,
)

WEEKDAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def get_doctor(session: Session, doctor_id: int) -> Doctor:
    doctor = session.get(Doctor, doctor_id)
    if not doctor:
        raise NotFound(f"Doctor {doctor_id} not found.")
    return doctor


def summary(doctor: Doctor) -> DoctorSummary:
    return DoctorSummary(id=doctor.id, name=doctor.name, speciality=doctor.speciality)


def schedule_of(session: Session, doctor_id: int) -> list[DoctorSchedule]:
    return list(
        session.exec(
            select(DoctorSchedule)
            .where(DoctorSchedule.doctor_id == doctor_id)
            .order_by(col(DoctorSchedule.weekday), col(DoctorSchedule.start_time))
        )
    )


def to_read(session: Session, doctor: Doctor) -> DoctorRead:
    leaves = session.exec(
        select(DoctorLeave)
        .where(DoctorLeave.doctor_id == doctor.id, DoctorLeave.day >= date.today())
        .order_by(col(DoctorLeave.day))
    )
    return DoctorRead(
        id=doctor.id,
        name=doctor.name,
        speciality=doctor.speciality,
        phone=doctor.phone,
        active=doctor.active,
        schedule=[
            ScheduleBlock(
                weekday=b.weekday,
                start_time=b.start_time,
                end_time=b.end_time,
                slot_minutes=b.slot_minutes,
            )
            for b in schedule_of(session, doctor.id)
        ],
        leaves=[LeaveRead(id=l.id, day=l.day, reason=l.reason) for l in leaves],
    )


def list_doctors(session: Session, speciality: str = "", include_inactive: bool = False) -> list[Doctor]:
    query = select(Doctor).order_by(col(Doctor.name))
    if not include_inactive:
        query = query.where(Doctor.active == True)  # noqa: E712
    doctors = list(session.exec(query))
    if speciality:
        needle = speciality.lower().strip()
        doctors = [d for d in doctors if needle in d.speciality.lower() or d.speciality.lower() in needle]
    return doctors


def create_doctor(session: Session, data: DoctorCreate) -> Doctor:
    doctor = Doctor(**data.model_dump())
    session.add(doctor)
    session.commit()
    session.refresh(doctor)
    return doctor


def update_doctor(session: Session, doctor_id: int, data: DoctorUpdate) -> Doctor:
    doctor = get_doctor(session, doctor_id)
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(doctor, key, value)
    session.add(doctor)
    session.commit()
    session.refresh(doctor)
    return doctor


def replace_schedule(session: Session, doctor_id: int, blocks: list[ScheduleBlock]) -> None:
    get_doctor(session, doctor_id)
    for block in blocks:
        if block.end_time <= block.start_time:
            raise ClinicError(f"{WEEKDAY_NAMES[block.weekday]}: end time must be after start time.")
    session.exec(delete(DoctorSchedule).where(DoctorSchedule.doctor_id == doctor_id))
    for block in blocks:
        session.add(DoctorSchedule(doctor_id=doctor_id, **block.model_dump()))
    session.commit()


def add_leave(session: Session, doctor_id: int, data: LeaveCreate) -> DoctorLeave:
    get_doctor(session, doctor_id)
    leave = DoctorLeave(doctor_id=doctor_id, day=data.day, reason=data.reason)
    session.add(leave)
    session.commit()
    session.refresh(leave)
    return leave


def remove_leave(session: Session, doctor_id: int, leave_id: int) -> None:
    leave = session.get(DoctorLeave, leave_id)
    if not leave or leave.doctor_id != doctor_id:
        raise NotFound(f"Leave {leave_id} not found.")
    session.delete(leave)
    session.commit()


def is_on_leave(session: Session, doctor_id: int, day: date) -> bool:
    return (
        session.exec(
            select(DoctorLeave).where(DoctorLeave.doctor_id == doctor_id, DoctorLeave.day == day)
        ).first()
        is not None
    )


def describe_hours(session: Session, doctor_id: int) -> str:
    """Human-readable weekly hours, e.g. 'Monday 10:00-14:00; Wednesday 10:00-14:00'."""
    parts = [
        f"{WEEKDAY_NAMES[b.weekday]} {b.start_time:%H:%M}-{b.end_time:%H:%M}"
        for b in schedule_of(session, doctor_id)
    ]
    return "; ".join(parts) or "no working hours set"
