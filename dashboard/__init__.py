"""Clinic dashboard: doctors, schedules, patients and appointments.

- models.py / database.py : the data, stored in SQLite (backend/data/clinic.db)
- services/               : the clinic rules (free slots, booking, cancelling...)
- routes/                 : the HTTP API used by the dashboard frontend

The voice agent's tools (voice_agent/tools.py) call the same services, so a
booking made by phone and one made on the dashboard follow identical rules.
"""
