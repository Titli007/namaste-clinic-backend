from fastapi import APIRouter

from dashboard.routes import appointments, availability, doctors, patients

dashboard_router = APIRouter(prefix="/dashboard")
dashboard_router.include_router(doctors.router)
dashboard_router.include_router(availability.router)
dashboard_router.include_router(patients.router)
dashboard_router.include_router(appointments.router)
