"""Sample data so the dashboard and voice agent have something to work with.

Runs only when the database has no doctors. All names are fictional.
"""

from datetime import date, datetime, time, timedelta

from sqlmodel import Session, select

from dashboard.models import (
    Appointment,
    AppointmentKind,
    AppointmentStatus,
    Doctor,
    DoctorSchedule,
    Patient,
)

MON, TUE, WED, THU, FRI, SAT = range(6)

# name, speciality, weekly blocks: (weekdays, start, end, slot minutes)
SAMPLE_DOCTORS = [
    ("Dr. Priya Sharma", "General Physician", [((MON, TUE, WED, THU, FRI, SAT), "09:00", "13:00", 15),
                                               ((MON, TUE, WED, THU, FRI), "17:00", "20:00", 15)]),
    ("Dr. Arjun Mehta", "Dermatologist", [((MON, WED, FRI), "10:00", "14:00", 20)]),
    ("Dr. Kavita Rao", "Paediatrician", [((MON, TUE, WED, THU, FRI), "09:30", "12:30", 20)]),
    ("Dr. Rohan Iyer", "Cardiologist", [((TUE, THU, SAT), "11:00", "15:00", 30)]),
    ("Dr. Sneha Kulkarni", "Gynaecologist", [((MON, TUE, WED, THU, FRI, SAT), "16:00", "19:00", 30)]),
    ("Dr. Imran Khan", "Orthopaedic", [((TUE, WED, FRI, SAT), "10:00", "13:00", 30)]),
]

SAMPLE_PATIENTS = [
    ("Rahul Verma", "9876543210", 34, "male"),
    ("Anjali Gupta", "9123456780", 28, "female"),
    ("Suresh Patel", "9988776655", 61, "male"),
]


def _t(value: str) -> time:
    return time.fromisoformat(value)


def _next_weekday(start: date, weekday: int) -> date:
    return start + timedelta(days=(weekday - start.weekday()) % 7 or 7)


def seed_if_empty(session: Session) -> None:
    if session.exec(select(Doctor)).first():
        return

    doctors = []
    for name, speciality, blocks in SAMPLE_DOCTORS:
        doctor = Doctor(name=name, speciality=speciality)
        session.add(doctor)
        session.flush()
        doctors.append(doctor)
        for weekdays, start, end, slot in blocks:
            for weekday in weekdays:
                session.add(
                    DoctorSchedule(
                        doctor_id=doctor.id,
                        weekday=weekday,
                        start_time=_t(start),
                        end_time=_t(end),
                        slot_minutes=slot,
                    )
                )

    patients = []
    for name, phone, age, gender in SAMPLE_PATIENTS:
        patient = Patient(name=name, phone=phone, age=age, gender=gender)
        session.add(patient)
        session.flush()
        patients.append(patient)

    # A past visit and some upcoming ones, relative to today
    today = date.today()
    sharma, mehta, _, iyer, *_ = doctors
    rahul, anjali, suresh = patients

    past_visit = Appointment(
        patient_id=suresh.id,
        doctor_id=iyer.id,
        start=datetime.combine(today - timedelta(days=14), time(11, 0)),
        end=datetime.combine(today - timedelta(days=14), time(11, 30)),
        status=AppointmentStatus.completed,
        reason="Chest pain check-up",
    )
    session.add(past_visit)
    session.flush()

    next_tue = _next_weekday(today, TUE)
    next_mon = _next_weekday(today, MON)
    next_wed = _next_weekday(today, WED)
    session.add_all(
        [
            Appointment(
                patient_id=suresh.id,
                doctor_id=iyer.id,
                start=datetime.combine(next_tue, time(11, 30)),
                end=datetime.combine(next_tue, time(12, 0)),
                kind=AppointmentKind.follow_up,
                follow_up_of=past_visit.id,
                reason="Follow-up after ECG",
            ),
            Appointment(
                patient_id=rahul.id,
                doctor_id=sharma.id,
                start=datetime.combine(next_mon, time(9, 30)),
                end=datetime.combine(next_mon, time(9, 45)),
                reason="Fever and cough",
            ),
            Appointment(
                patient_id=anjali.id,
                doctor_id=mehta.id,
                start=datetime.combine(next_wed, time(10, 20)),
                end=datetime.combine(next_wed, time(10, 40)),
                reason="Skin rash",
            ),
        ]
    )
    session.commit()
