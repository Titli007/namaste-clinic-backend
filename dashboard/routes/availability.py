from datetime import date

from fastapi import APIRouter, Depends
from sqlmodel import Session

from dashboard.database import get_session
from dashboard.schemas import DoctorAvailability
from dashboard.services import availability as service
from dashboard.services import doctors as doctor_service

router = APIRouter(prefix="/availability", tags=["dashboard: availability"])


@router.get("", response_model=list[DoctorAvailability])
def get_availability(
    day: date,
    doctor_id: int | None = None,
    speciality: str = "",
    session: Session = Depends(get_session),
):
    """Free slots on `day` for one doctor, a speciality, or every doctor."""
    if doctor_id:
        doctors = [doctor_service.get_doctor(session, doctor_id)]
    else:
        doctors = doctor_service.list_doctors(session, speciality)
    return [service.doctor_availability(session, d, day) for d in doctors]
