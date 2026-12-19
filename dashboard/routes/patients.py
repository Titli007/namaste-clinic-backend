from fastapi import APIRouter, Depends, status
from sqlmodel import Session

from dashboard.database import get_session
from dashboard.schemas import PatientCreate, PatientDetail, PatientRead, PatientUpdate
from dashboard.services import appointments as appointment_service
from dashboard.services import patients as service

router = APIRouter(prefix="/patients", tags=["dashboard: patients"])


@router.get("", response_model=list[PatientRead])
def list_patients(search: str = "", session: Session = Depends(get_session)):
    return [service.to_read(session, p) for p in service.list_patients(session, search)]


@router.post("", response_model=PatientRead, status_code=status.HTTP_201_CREATED)
def create_patient(data: PatientCreate, session: Session = Depends(get_session)):
    return service.to_read(session, service.create_patient(session, data))


@router.get("/{patient_id}", response_model=PatientDetail)
def get_patient(patient_id: int, session: Session = Depends(get_session)):
    patient = service.get_patient(session, patient_id)
    history = appointment_service.list_appointments(session, patient_id=patient_id)
    return PatientDetail(
        **service.to_read(session, patient).model_dump(),
        appointments=[appointment_service.to_read(session, a) for a in reversed(history)],
    )


@router.patch("/{patient_id}", response_model=PatientRead)
def update_patient(patient_id: int, data: PatientUpdate, session: Session = Depends(get_session)):
    return service.to_read(session, service.update_patient(session, patient_id, data))
