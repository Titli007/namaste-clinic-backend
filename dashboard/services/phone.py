"""Phone numbers: patients are identified by their 10-digit mobile number."""

import re

from dashboard.errors import ClinicError


def normalize_phone(raw: str) -> str:
    """'+91 98765-43210' or '98765 43210' -> '9876543210'."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) > 10:
        digits = digits[-10:]  # drop country code / leading 0
    if len(digits) != 10:
        raise ClinicError(f"Phone number must have 10 digits (got '{raw}').")
    return digits
