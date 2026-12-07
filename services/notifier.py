"""
Notifications (FR4, FR5, FR9, FR10, FR11). New in the refined design (fix 5).

Email and SMS delivery is done by an external gateway, which is out of
scope (Phase 1, Section 2.2). So the prototype has a Notifier interface
and a simulated version that prints the message and keeps a copy.
A real SMS/email gateway could be plugged in later without changing
any controller (Open/Closed + Dependency Inversion).
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List


class Notification:
    def __init__(self, channel: str, to: str, subject: str, body: str, sent_at: datetime):
        self.channel = channel  # "EMAIL" or "SMS"
        self.to = to
        self.subject = subject
        self.body = body
        self.sent_at = sent_at

    def __str__(self) -> str:
        return f"[{self.channel} to {self.to} at {self.sent_at:%d %b %Y %I:%M %p}] {self.subject}: {self.body}"


class Notifier(ABC):
    @abstractmethod
    def send_email(self, to: str, subject: str, body: str, sent_at: datetime) -> None:
        """Send an email."""

    @abstractmethod
    def send_sms(self, to: str, body: str, sent_at: datetime) -> None:
        """Send a text message."""


class SimulatedNotifier(Notifier):
    """Prints every message and keeps it in an outbox list (used by tests and the demo)."""

    def __init__(self, echo: bool = True):
        self._outbox: List[Notification] = []
        self._echo = echo

    @property
    def outbox(self) -> List[Notification]:
        return list(self._outbox)

    def _deliver(self, note: Notification) -> None:
        self._outbox.append(note)
        if self._echo:
            print(f"   >> {note}")

    def send_email(self, to: str, subject: str, body: str, sent_at: datetime) -> None:
        self._deliver(Notification("EMAIL", to, subject, body, sent_at))

    def send_sms(self, to: str, body: str, sent_at: datetime) -> None:
        self._deliver(Notification("SMS", to, "SMS", body, sent_at))
