"""
Shared parts of every controller (the C in MVC).

Controllers hold the business logic. They get the repository, clock and
notifier passed in from outside (dependency injection), so the tests can
give them in-memory versions and the app can give them the JSON ones.
"""
from models.users import User
from repository.repository import Repository
from services.clock import Clock
from services.notifier import Notifier


class ParkingError(Exception):
    """A business rule was broken. The views catch it and show the message."""


class BaseController:
    def __init__(self, repo: Repository, clock: Clock, notifier: Notifier):
        self._repo = repo
        self._clock = clock
        self._notifier = notifier

    def _now(self):
        return self._clock.now()

    def _require_role(self, user: User, *allowed_types) -> None:
        """Role-based access control (NFR2 i): only the right role can do the action."""
        if not isinstance(user, allowed_types):
            raise ParkingError("You don't have permission to do this.")

    def _save(self, actor: User, action: str, details: str) -> None:
        self._repo.audit(actor.user_id if actor else "SYSTEM", action, details, self._now())
        self._repo.save()
