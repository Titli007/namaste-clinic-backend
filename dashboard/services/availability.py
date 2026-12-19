"""Free appointment slots: weekly schedule minus leave days and booked appointments."""

from datetime import date, datetime, timedelta

from sqlmodel import Session, select

from dashboard.models import Appointment, AppointmentStatus, Doctor
from dashboard.schemas import DoctorAvailability, Slot
from dashboard.services import doctors as doctor_service


def _booked(session: Session, doctor_id: int, day: date, ignore_id: int | None = None) -> list[Appointment]:
    start_of_day = datetime.combine(day, datetime.min.time())
    appointments = session.exec(
        select(Appointment).where(
            Appointment.doctor_id == doctor_id,
            Appointment.status == AppointmentStatus.scheduled,
            Appointment.start >= start_of_day,
            Appointment.start < start_of_day + timedelta(days=1),
        )
    )
    return [a for a in appointments if a.id != ignore_id]


def free_slots(
    session: Session,
    doctor: Doctor,
    day: date,
    ignore_appointment_id: int | None = None,
) -> list[Slot]:
    """All bookable slots for a doctor on a day (future times only)."""
    if not doctor.active or doctor_service.is_on_leave(session, doctor.id, day):
        return []

    booked = _booked(session, doctor.id, day, ignore_appointment_id)
    now = datetime.now()
    slots: list[Slot] = []

    for block in doctor_service.schedule_of(session, doctor.id):
        if block.weekday != day.weekday():
            continue
        step = timedelta(minutes=block.slot_minutes)
        start = datetime.combine(day, block.start_time)
        block_end = datetime.combine(day, block.end_time)
        while start + step <= block_end:
            end = start + step
            overlaps = any(a.start < end and start < a.end for a in booked)
            if start > now and not overlaps:
                slots.append(Slot(start=start, end=end))
            start = end
    return slots


def doctor_availability(session: Session, doctor: Doctor, day: date) -> DoctorAvailability:
    hours = [
        f"{b.start_time:%H:%M}-{b.end_time:%H:%M}"
        for b in doctor_service.schedule_of(session, doctor.id)
        if b.weekday == day.weekday()
    ]
    return DoctorAvailability(
        doctor=doctor_service.summary(doctor),
        day=day,
        on_leave=doctor_service.is_on_leave(session, doctor.id, day),
        working_hours=hours,
        slots=free_slots(session, doctor, day),
    )


def find_slot(
    session: Session,
    doctor: Doctor,
    start: datetime,
    ignore_appointment_id: int | None = None,
) -> Slot | None:
    """The free slot starting exactly at `start`, if there is one."""
    for slot in free_slots(session, doctor, start.date(), ignore_appointment_id):
        if slot.start == start:
            return slot
    return None


def next_available_days(session: Session, doctor: Doctor, after: date, days: int = 14, limit: int = 3) -> list[date]:
    """The next few days (after `after`) on which the doctor has free slots."""
    found = []
    for offset in range(1, days + 1):
        day = after + timedelta(days=offset)
        if free_slots(session, doctor, day):
            found.append(day)
            if len(found) == limit:
                break
    return found
