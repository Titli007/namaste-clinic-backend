"""Booking, cancelling, rescheduling and completing appointments."""

from datetime import date, datetime, timedelta

from sqlmodel import Session, col, select

from dashboard.errors import ClinicError, Conflict, NotFound
from dashboard.models import (
    Appointment,
    AppointmentKind,
    AppointmentStatus,
    BookingSource,
    Doctor,
    Patient,
)
from dashboard.schemas import AppointmentRead
from dashboard.services import availability
from dashboard.services import doctors as doctor_service
from dashboard.services import patients as patient_service


def get_appointment(session: Session, appointment_id: int) -> Appointment:
    appointment = session.get(Appointment, appointment_id)
    if not appointment:
        raise NotFound(f"Appointment {appointment_id} not found.")
    return appointment


def to_read(session: Session, appointment: Appointment) -> AppointmentRead:
    patient = session.get(Patient, appointment.patient_id)
    doctor = session.get(Doctor, appointment.doctor_id)
    return AppointmentRead(
        **appointment.model_dump(exclude={"patient_id", "doctor_id"}),
        patient=patient_service.summary(patient),
        doctor=doctor_service.summary(doctor),
    )


def list_appointments(
    session: Session,
    *,
    day: date | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    doctor_id: int | None = None,
    patient_id: int | None = None,
    status: AppointmentStatus | None = None,
) -> list[Appointment]:
    query = select(Appointment).order_by(col(Appointment.start))
    if day:
        date_from = date_to = day
    if date_from:
        query = query.where(Appointment.start >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        query = query.where(Appointment.start < datetime.combine(date_to + timedelta(days=1), datetime.min.time()))
    if doctor_id:
        query = query.where(Appointment.doctor_id == doctor_id)
    if patient_id:
        query = query.where(Appointment.patient_id == patient_id)
    if status:
        query = query.where(Appointment.status == status)
    return list(session.exec(query))


def book(
    session: Session,
    *,
    doctor_id: int,
    start: datetime,
    patient_id: int | None = None,
    patient_name: str | None = None,
    patient_phone: str | None = None,
    kind: AppointmentKind = AppointmentKind.consultation,
    reason: str = "",
    follow_up_of: int | None = None,
    source: BookingSource = BookingSource.dashboard,
) -> Appointment:
    doctor = doctor_service.get_doctor(session, doctor_id)
    if not patient_id and not (patient_name and patient_phone):
        raise ClinicError("Give an existing patient, or the patient's name and phone number.")

    # Check the slot first, so a failed booking never registers a new patient
    slot = availability.find_slot(session, doctor, start.replace(second=0, microsecond=0))
    if not slot:
        raise Conflict(
            f"{doctor.name} is not free at {start:%d %b %Y %H:%M}. "
            "Check availability and pick one of the free slots."
        )

    if patient_id:
        patient = patient_service.get_patient(session, patient_id)
    else:
        patient = patient_service.find_or_register(session, patient_name, patient_phone)

    if follow_up_of:
        previous = get_appointment(session, follow_up_of)
        if previous.patient_id != patient.id:
            raise ClinicError("A follow-up must be for the same patient as the original visit.")
        kind = AppointmentKind.follow_up

    appointment = Appointment(
        patient_id=patient.id,
        doctor_id=doctor.id,
        start=slot.start,
        end=slot.end,
        kind=kind,
        reason=reason,
        follow_up_of=follow_up_of,
        source=source,
    )
    session.add(appointment)
    session.commit()
    session.refresh(appointment)
    return appointment


def _require_scheduled(appointment: Appointment) -> None:
    if appointment.status != AppointmentStatus.scheduled:
        raise Conflict(f"Appointment {appointment.id} is already {appointment.status.value}.")


def cancel(session: Session, appointment_id: int) -> Appointment:
    appointment = get_appointment(session, appointment_id)
    _require_scheduled(appointment)
    appointment.status = AppointmentStatus.cancelled
    session.add(appointment)
    session.commit()
    session.refresh(appointment)
    return appointment


def reschedule(
    session: Session,
    appointment_id: int,
    new_start: datetime,
    doctor_id: int | None = None,
) -> Appointment:
    appointment = get_appointment(session, appointment_id)
    _require_scheduled(appointment)
    doctor = doctor_service.get_doctor(session, doctor_id or appointment.doctor_id)

    slot = availability.find_slot(
        session, doctor, new_start.replace(second=0, microsecond=0), ignore_appointment_id=appointment.id
    )
    if not slot:
        raise Conflict(f"{doctor.name} is not free at {new_start:%d %b %Y %H:%M}.")

    appointment.doctor_id = doctor.id
    appointment.start = slot.start
    appointment.end = slot.end
    session.add(appointment)
    session.commit()
    session.refresh(appointment)
    return appointment


def set_status(session: Session, appointment_id: int, status: AppointmentStatus) -> Appointment:
    """Mark a scheduled appointment as completed or no-show."""
    appointment = get_appointment(session, appointment_id)
    _require_scheduled(appointment)
    appointment.status = status
    session.add(appointment)
    session.commit()
    session.refresh(appointment)
    return appointment


def upcoming_for_patient(session: Session, patient_id: int) -> list[Appointment]:
    return list(
        session.exec(
            select(Appointment)
            .where(
                Appointment.patient_id == patient_id,
                Appointment.status == AppointmentStatus.scheduled,
                Appointment.start >= datetime.now(),
            )
            .order_by(col(Appointment.start))
        )
    )
