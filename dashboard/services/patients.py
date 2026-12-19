"""Patients."""

from datetime import datetime

from sqlmodel import Session, col, or_, select

from dashboard.errors import Conflict, NotFound
from dashboard.models import Appointment, AppointmentStatus, Patient
from dashboard.schemas import PatientCreate, PatientRead, PatientSummary, PatientUpdate
from dashboard.services.phone import normalize_phone


def get_patient(session: Session, patient_id: int) -> Patient:
    patient = session.get(Patient, patient_id)
    if not patient:
        raise NotFound(f"Patient {patient_id} not found.")
    return patient


def find_by_phone(session: Session, phone: str) -> Patient | None:
    return session.exec(select(Patient).where(Patient.phone == normalize_phone(phone))).first()


def summary(patient: Patient) -> PatientSummary:
    return PatientSummary(id=patient.id, name=patient.name, phone=patient.phone)


def to_read(session: Session, patient: Patient) -> PatientRead:
    last_visit = session.exec(
        select(Appointment.start)
        .where(Appointment.patient_id == patient.id, Appointment.status == AppointmentStatus.completed)
        .order_by(col(Appointment.start).desc())
    ).first()
    next_appointment = session.exec(
        select(Appointment.start)
        .where(
            Appointment.patient_id == patient.id,
            Appointment.status == AppointmentStatus.scheduled,
            Appointment.start >= datetime.now(),
        )
        .order_by(col(Appointment.start))
    ).first()
    return PatientRead(
        **patient.model_dump(),
        last_visit=last_visit,
        next_appointment=next_appointment,
    )


def list_patients(session: Session, search: str = "") -> list[Patient]:
    query = select(Patient).order_by(col(Patient.name))
    if search.strip():
        term = f"%{search.strip()}%"
        query = query.where(or_(col(Patient.name).ilike(term), col(Patient.phone).like(term)))
    return list(session.exec(query))


def create_patient(session: Session, data: PatientCreate) -> Patient:
    phone = normalize_phone(data.phone)
    if find_by_phone(session, phone):
        raise Conflict(f"A patient with phone {phone} already exists.")
    patient = Patient(**{**data.model_dump(), "phone": phone, "name": data.name.strip()})
    session.add(patient)
    session.commit()
    session.refresh(patient)
    return patient


def update_patient(session: Session, patient_id: int, data: PatientUpdate) -> Patient:
    patient = get_patient(session, patient_id)
    changes = data.model_dump(exclude_unset=True)
    if "phone" in changes:
        changes["phone"] = normalize_phone(changes["phone"])
        other = find_by_phone(session, changes["phone"])
        if other and other.id != patient_id:
            raise Conflict(f"Another patient already uses phone {changes['phone']}.")
    for key, value in changes.items():
        setattr(patient, key, value)
    session.add(patient)
    session.commit()
    session.refresh(patient)
    return patient


def find_or_register(session: Session, name: str, phone: str) -> Patient:
    """Existing patient with this phone, or a new one."""
    patient = find_by_phone(session, phone)
    if patient:
        return patient
    return create_patient(session, PatientCreate(name=name, phone=phone))
