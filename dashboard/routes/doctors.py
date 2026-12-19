from fastapi import APIRouter, Depends, status
from sqlmodel import Session

from dashboard.database import get_session
from dashboard.schemas import DoctorCreate, DoctorRead, DoctorUpdate, LeaveCreate, LeaveRead, ScheduleBlock
from dashboard.services import doctors as service

router = APIRouter(prefix="/doctors", tags=["dashboard: doctors"])


@router.get("", response_model=list[DoctorRead])
def list_doctors(
    speciality: str = "",
    include_inactive: bool = False,
    session: Session = Depends(get_session),
):
    return [service.to_read(session, d) for d in service.list_doctors(session, speciality, include_inactive)]


@router.post("", response_model=DoctorRead, status_code=status.HTTP_201_CREATED)
def create_doctor(data: DoctorCreate, session: Session = Depends(get_session)):
    return service.to_read(session, service.create_doctor(session, data))


@router.get("/{doctor_id}", response_model=DoctorRead)
def get_doctor(doctor_id: int, session: Session = Depends(get_session)):
    return service.to_read(session, service.get_doctor(session, doctor_id))


@router.patch("/{doctor_id}", response_model=DoctorRead)
def update_doctor(doctor_id: int, data: DoctorUpdate, session: Session = Depends(get_session)):
    return service.to_read(session, service.update_doctor(session, doctor_id, data))


@router.put("/{doctor_id}/schedule", response_model=DoctorRead)
def replace_schedule(doctor_id: int, blocks: list[ScheduleBlock], session: Session = Depends(get_session)):
    service.replace_schedule(session, doctor_id, blocks)
    return service.to_read(session, service.get_doctor(session, doctor_id))


@router.post("/{doctor_id}/leaves", response_model=LeaveRead, status_code=status.HTTP_201_CREATED)
def add_leave(doctor_id: int, data: LeaveCreate, session: Session = Depends(get_session)):
    leave = service.add_leave(session, doctor_id, data)
    return LeaveRead(id=leave.id, day=leave.day, reason=leave.reason)


@router.delete("/{doctor_id}/leaves/{leave_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_leave(doctor_id: int, leave_id: int, session: Session = Depends(get_session)):
    service.remove_leave(session, doctor_id, leave_id)
