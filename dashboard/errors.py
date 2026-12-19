"""Errors raised by the clinic rules. Each carries the HTTP status to return."""


class ClinicError(Exception):
    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFound(ClinicError):
    status_code = 404


class Conflict(ClinicError):
    """E.g. the slot was just taken, or the doctor is on leave."""

    status_code = 409
