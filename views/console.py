"""
Console helpers and the BaseView every screen inherits from (the V in MVC).
Views only read input and print output. They never change a model
directly: they call a controller and show the result or the error.
"""
from abc import ABC, abstractmethod
from typing import Callable, List, Optional, Sequence, Tuple

from controllers.base_controller import ParkingError


def line(char: str = "-", width: int = 60) -> None:
    print(char * width)


def header(title: str) -> None:
    print()
    line("=")
    print(f"  {title}")
    line("=")


def ask(prompt: str) -> str:
    return input(f"{prompt}: ").strip()


def ask_int(prompt: str, minimum: Optional[int] = None) -> int:
    while True:
        text = ask(prompt)
        try:
            value = int(text)
            if minimum is not None and value < minimum:
                print(f"  Please enter a number of at least {minimum}.")
                continue
            return value
        except ValueError:
            print("  Please enter a whole number.")


def choose(title: str, items: Sequence, label: Callable = str) -> Optional[object]:
    """Shows a numbered list and returns the picked item (or None for Back)."""
    if not items:
        print("  (nothing to show)")
        return None
    print(f"\n{title}")
    for i, item in enumerate(items, start=1):
        print(f"  {i}. {label(item)}")
    print("  0. Back")
    while True:
        pick = ask("Choose")
        if pick == "0":
            return None
        if pick.isdigit() and 1 <= int(pick) <= len(items):
            return items[int(pick) - 1]
        print("  Invalid choice.")


def show_list(title: str, items: Sequence) -> None:
    print(f"\n{title}")
    if not items:
        print("  (none)")
    for item in items:
        print(f"  {item}")


def success(message: str) -> None:
    print(f"\n  OK: {message}")


def error(message: str) -> None:
    print(f"\n  ERROR: {message}")


class BaseView(ABC):
    """Every role's screen is a menu. Subclasses only list their options."""

    def __init__(self, app, user):
        self.app = app
        self.user = user

    @abstractmethod
    def title(self) -> str: ...

    @abstractmethod
    def options(self) -> List[Tuple[str, Callable]]: ...

    def run(self) -> None:
        while True:
            header(f"{self.title()} - {self.user.name}")
            opts = self.options()
            for i, (text, _) in enumerate(opts, start=1):
                print(f"  {i}. {text}")
            print("  0. Log out")
            pick = ask("Choose")
            if pick == "0":
                return
            if not (pick.isdigit() and 1 <= int(pick) <= len(opts)):
                error("Invalid choice.")
                continue
            try:
                opts[int(pick) - 1][1]()
            except ParkingError as e:
                error(str(e))
