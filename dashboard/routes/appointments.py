from datetime import date

from fastapi import APIRouter, Depends, status
from sqlmodel import Session

from dashboard.database import get_session
from dashboard.models import AppointmentStatus, BookingSource
from dashboard.schemas import AppointmentCreate, AppointmentRead, AppointmentReschedule
from dashboard.services import appointments as service

router = APIRouter(prefix="/appointments", tags=["dashboard: appointments"])


@router.get("", response_model=list[AppointmentRead])
def list_appointments(
    day: date | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    doctor_id: int | None = None,
    patient_id: int | None = None,
    status: AppointmentStatus | None = None,
    session: Session = Depends(get_session),
):
    appointments = service.list_appointments(
        session,
        day=day,
        date_from=date_from,
        date_to=date_to,
        doctor_id=doctor_id,
        patient_id=patient_id,
        status=status,
    )
    return [service.to_read(session, a) for a in appointments]


@router.post("", response_model=AppointmentRead, status_code=status.HTTP_201_CREATED)
def create_appointment(data: AppointmentCreate, session: Session = Depends(get_session)):
    appointment = service.book(session, **data.model_dump(), source=BookingSource.dashboard)
    return service.to_read(session, appointment)


@router.post("/{appointment_id}/cancel", response_model=AppointmentRead)
def cancel_appointment(appointment_id: int, session: Session = Depends(get_session)):
    return service.to_read(session, service.cancel(session, appointment_id))


@router.post("/{appointment_id}/reschedule", response_model=AppointmentRead)
def reschedule_appointment(appointment_id: int, data: AppointmentReschedule, session: Session = Depends(get_session)):
    return service.to_read(session, service.reschedule(session, appointment_id, data.start, data.doctor_id))


@router.post("/{appointment_id}/complete", response_model=AppointmentRead)
def complete_appointment(appointment_id: int, session: Session = Depends(get_session)):
    return service.to_read(session, service.set_status(session, appointment_id, AppointmentStatus.completed))


@router.post("/{appointment_id}/no-show", response_model=AppointmentRead)
def mark_no_show(appointment_id: int, session: Session = Depends(get_session)):
    return service.to_read(session, service.set_status(session, appointment_id, AppointmentStatus.no_show))
