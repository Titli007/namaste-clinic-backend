"""FastAPI entry point.

Run:  uvicorn main:app --reload
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.routes import api_router
from core.config import get_settings
from core.log import setup_logging
from dashboard.database import init_db
from dashboard.errors import ClinicError
from dashboard.routes import dashboard_router

setup_logging()
init_db()

app = FastAPI(title="Namaste Clinic API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(get_settings().cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ClinicError)
def clinic_error_handler(_request: Request, error: ClinicError) -> JSONResponse:
    """Clinic rule violations (slot taken, not found...) become clear API errors."""
    return JSONResponse(status_code=error.status_code, content={"detail": error.message})


app.include_router(api_router)
app.include_router(dashboard_router)
