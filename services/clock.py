"""
Clock abstraction. The controllers ask a Clock for the time instead of
calling datetime.now() directly (Dependency Inversion). That way the
tests can move time forward, which AT5 needs ("move the system clock
to the expiry date"), and the demo menu can do the same.
"""
from abc import ABC, abstractmethod
from datetime import datetime, timedelta


class Clock(ABC):
    @abstractmethod
    def now(self) -> datetime:
        """Current date and time."""


class SystemClock(Clock):
    """Real time, plus an offset so the demo can jump forward in time."""

    def __init__(self):
        self._offset = timedelta(0)

    def now(self) -> datetime:
        return (datetime.now() + self._offset).replace(microsecond=0)

    def advance(self, delta: timedelta) -> None:
        self._offset += delta


class FixedClock(Clock):
    """A clock the tests control by hand."""

    def __init__(self, start: datetime):
        self._current = start

    def now(self) -> datetime:
        return self._current

    def set(self, moment: datetime) -> None:
        self._current = moment

    def advance(self, delta: timedelta) -> None:
        self._current += delta
