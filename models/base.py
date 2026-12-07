"""
Small helpers every model shares: converting dates to and from text,
so the models can be saved in a JSON file.
"""
from datetime import datetime
from typing import Optional

DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def dt_to_str(value: Optional[datetime]) -> Optional[str]:
    return value.strftime(DATE_FORMAT) if value else None


def str_to_dt(value: Optional[str]) -> Optional[datetime]:
    return datetime.strptime(value, DATE_FORMAT) if value else None


def end_of_day(moment: datetime) -> datetime:
    """11:59 PM on the same day (used by FR5 and FR7)."""
    return moment.replace(hour=23, minute=59, second=0, microsecond=0)
