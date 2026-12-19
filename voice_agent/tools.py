"""Tools the voice receptionist (LLM) can call.

Each tool runs the same clinic rules as the dashboard (dashboard/services), on
the same database. The LLM decides when to call them; their text results go
back to the LLM, which then answers the patient.
"""

from datetime import date, datetime, time

from livekit.agents import function_tool
from sqlmodel import Session

from core.log import get_logger
from dashboard.database import engine
from dashboard.errors import ClinicError
from dashboard.models import AppointmentKind, BookingSource
from dashboard.services import appointments as appointment_service
from dashboard.services import availability as availability_service
from dashboard.services import doctors as doctor_service
from dashboard.services import patients as patient_service

logger = get_logger("voice_agent.tools")
MAX_SLOTS_SPOKEN = 8


def _parse_day(value: str) -> date:
    try:
        return date.fromisoformat(value.strip())
    except ValueError as error:
        raise ClinicError(f"Date must be YYYY-MM-DD (got '{value}').") from error


def _parse_time(value: str) -> time:
    try:
        return time.fromisoformat(value.strip())
    except ValueError as error:
        raise ClinicError(f"Time must be HH:MM in 24-hour format (got '{value}').") from error


def _describe(appointment) -> str:
    return (
        f"appointment {appointment.id}: {appointment.doctor.name} ({appointment.doctor.speciality}) "
        f"on {appointment.start:%A %d %B %Y at %H:%M}, {appointment.kind.value.replace('_', '-')}"
        + (f", reason: {appointment.reason}" if appointment.reason else "")
    )


@function_tool
async def list_doctors(speciality: str | None = None) -> str:
    """List the clinic's doctors and their speciality.

    This does NOT tell you when a doctor is free: use check_availability for that.

    Args:
        speciality: Optional filter, e.g. "dermatologist" or "cardiologist". Empty for all doctors.
    """
    logger.info("TOOL list_doctors(speciality=%r)", speciality)
    with Session(engine) as session:
        doctors = doctor_service.list_doctors(session, speciality or "")
        if not doctors:
            return f"No doctor found for '{speciality}'."
        return "\n".join(
            f"doctor_id {d.id}: {d.name}, {d.speciality}"
            for d in doctors
        )


@function_tool
async def check_availability(day: str, doctor_id: int | None = None, speciality: str | None = None) -> str:
    """Find free appointment times on a day, for one doctor or for a speciality.

    Always call this before offering times to the patient. Never guess times.

    Args:
        day: The date, YYYY-MM-DD.
        doctor_id: The doctor's id from list_doctors, or empty to search by speciality.
        speciality: Used when doctor_id is empty, e.g. "dermatologist". Empty for all doctors.
    """
    logger.info("TOOL check_availability(day=%r, doctor_id=%r, speciality=%r)", day, doctor_id, speciality)
    try:
        with Session(engine) as session:
            target_day = _parse_day(day)
            if doctor_id:
                doctors = [doctor_service.get_doctor(session, doctor_id)]
            else:
                doctors = doctor_service.list_doctors(session, speciality or "")
            if not doctors:
                return f"No doctor found for '{speciality}'."

            lines = []
            for doctor in doctors:
                info = availability_service.doctor_availability(session, doctor, target_day)
                header = f"{doctor.name} (doctor_id {doctor.id}, {doctor.speciality})"
                if info.slots:
                    times = ", ".join(f"{s.start:%H:%M}" for s in info.slots[:MAX_SLOTS_SPOKEN])
                    more = f" and {len(info.slots) - MAX_SLOTS_SPOKEN} more" if len(info.slots) > MAX_SLOTS_SPOKEN else ""
                    lines.append(f"{header}: free at {times}{more} on {target_day:%A %d %B}.")
                else:
                    if info.on_leave:
                        why = "is on leave"
                    elif not info.working_hours:
                        why = "does not work on that day"
                    else:
                        why = "is fully booked"
                    upcoming = availability_service.next_available_days(session, doctor, target_day)
                    next_text = ", ".join(f"{d:%A %d %B}" for d in upcoming) or "nothing in the next two weeks"
                    lines.append(f"{header} {why} on {target_day:%A %d %B}. Next free days: {next_text}.")
            return "\n".join(lines)
    except ClinicError as error:
        return f"Could not check availability: {error.message}"


@function_tool
async def book_appointment(
    doctor_id: int,
    day: str,
    start_time: str,
    patient_name: str,
    phone: str,
    reason: str | None = None,
    is_follow_up: bool | None = None,
) -> str:
    """Book an appointment. Only call after the patient has confirmed every detail.

    Args:
        doctor_id: The doctor's id.
        day: The date, YYYY-MM-DD.
        start_time: A free time from check_availability, HH:MM 24-hour.
        patient_name: The patient's full name.
        phone: The patient's 10-digit mobile number.
        reason: Short reason for the visit.
        is_follow_up: True if this is a follow-up to an earlier visit.
    """
    logger.info("TOOL book_appointment(doctor_id=%r, day=%r, time=%r, name=%r)", doctor_id, day, start_time, patient_name)
    try:
        with Session(engine) as session:
            start = datetime.combine(_parse_day(day), _parse_time(start_time))
            appointment = appointment_service.book(
                session,
                doctor_id=doctor_id,
                start=start,
                patient_name=patient_name,
                patient_phone=phone,
                kind=AppointmentKind.follow_up if is_follow_up else AppointmentKind.consultation,
                reason=reason or "",
                source=BookingSource.voice,
            )
            return "Booked " + _describe(appointment_service.to_read(session, appointment))
    except ClinicError as error:
        return f"Could not book: {error.message}"


@function_tool
async def find_appointments(phone: str) -> str:
    """Look up a patient's upcoming appointments and last visit by their phone number.

    Args:
        phone: The patient's 10-digit mobile number.
    """
    logger.info("TOOL find_appointments(phone=***%s)", phone[-4:])
    try:
        with Session(engine) as session:
            patient = patient_service.find_by_phone(session, phone)
            if not patient:
                return "No patient is registered with that phone number."
            details = patient_service.to_read(session, patient)
            upcoming = appointment_service.upcoming_for_patient(session, patient.id)
            lines = [f"Patient: {patient.name}."]
            if details.last_visit:
                lines.append(f"Last visit: {details.last_visit:%A %d %B %Y}.")
            if upcoming:
                lines += ["Upcoming " + _describe(appointment_service.to_read(session, a)) for a in upcoming]
            else:
                lines.append("No upcoming appointments.")
            return "\n".join(lines)
    except ClinicError as error:
        return f"Could not look up appointments: {error.message}"


def _owned_appointment(session: Session, appointment_id: int, phone: str):
    """The appointment, only if it belongs to the caller's phone number."""
    patient = patient_service.find_by_phone(session, phone)
    appointment = appointment_service.get_appointment(session, appointment_id)
    if not patient or appointment.patient_id != patient.id:
        raise ClinicError("That appointment is not registered with this phone number.")
    return appointment


@function_tool
async def cancel_appointment(appointment_id: int, phone: str) -> str:
    """Cancel an appointment. Only call after the patient has confirmed which one to cancel.

    Args:
        appointment_id: The id from find_appointments.
        phone: The patient's 10-digit mobile number (must match the appointment).
    """
    logger.info("TOOL cancel_appointment(id=%r)", appointment_id)
    try:
        with Session(engine) as session:
            _owned_appointment(session, appointment_id, phone)
            appointment = appointment_service.cancel(session, appointment_id)
            return "Cancelled " + _describe(appointment_service.to_read(session, appointment))
    except ClinicError as error:
        return f"Could not cancel: {error.message}"


@function_tool
async def reschedule_appointment(appointment_id: int, phone: str, new_day: str, new_start_time: str) -> str:
    """Move an appointment to a new free time with the same doctor.

    Only call after checking availability and getting the patient's confirmation.

    Args:
        appointment_id: The id from find_appointments.
        phone: The patient's 10-digit mobile number (must match the appointment).
        new_day: The new date, YYYY-MM-DD.
        new_start_time: A free time from check_availability, HH:MM 24-hour.
    """
    logger.info("TOOL reschedule_appointment(id=%r, day=%r, time=%r)", appointment_id, new_day, new_start_time)
    try:
        with Session(engine) as session:
            _owned_appointment(session, appointment_id, phone)
            new_start = datetime.combine(_parse_day(new_day), _parse_time(new_start_time))
            appointment = appointment_service.reschedule(session, appointment_id, new_start)
            return "Rescheduled to " + _describe(appointment_service.to_read(session, appointment))
    except ClinicError as error:
        return f"Could not reschedule: {error.message}"


RECEPTIONIST_TOOLS = [
    list_doctors,
    check_availability,
    book_appointment,
    find_appointments,
    cancel_appointment,
    reschedule_appointment,
]
