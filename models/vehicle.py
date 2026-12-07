"""
Vehicle (FR1, NFR5).

An Egyptian plate has 1 to 3 letters and 1 to 4 digits. The prototype
accepts Arabic or English letters so it can be typed on any keyboard.
"""
import re
from datetime import datetime
from typing import Optional

from models.base import dt_to_str, str_to_dt

_LETTERS = re.compile(r"^[A-Za-zء-ي]{1,3}$")
_NUMBERS = re.compile(r"^[0-9٠-٩]{1,4}$")


def normalize_plate(text: str) -> str:
    """'abc 123' and 'ABC123' are the same plate, so compare them in one form."""
    return "".join(text.split()).upper()


class Vehicle:
    def __init__(self, vehicle_id: str, owner_id: str, plate_letters: str, plate_number: str,
                 model: str, colour: str, plate_picture: str, car_picture: str,
                 registered_at: Optional[datetime] = None):
        self._vehicle_id = vehicle_id
        self._owner_id = owner_id
        self._plate_letters = "".join(plate_letters.split()).upper()
        self._plate_number = plate_number.strip()
        self._model = model.strip()
        self._colour = colour.strip()
        self._plate_picture = plate_picture.strip()
        self._car_picture = car_picture.strip()
        self._registered_at = registered_at

    @property
    def vehicle_id(self) -> str:
        return self._vehicle_id

    @property
    def owner_id(self) -> str:
        return self._owner_id

    @property
    def plate(self) -> str:
        return f"{self._plate_letters} {self._plate_number}"

    @property
    def plate_key(self) -> str:
        return normalize_plate(self.plate)

    @property
    def model(self) -> str:
        return self._model

    @property
    def colour(self) -> str:
        return self._colour

    def is_valid_plate(self) -> bool:
        return bool(_LETTERS.match(self._plate_letters)) and bool(_NUMBERS.match(self._plate_number))

    def has_all_fields(self) -> bool:
        return all([self._plate_letters, self._plate_number, self._model, self._colour,
                    self._plate_picture, self._car_picture])

    def __str__(self) -> str:
        return f"[{self._vehicle_id}] {self.plate} - {self._colour} {self._model}"

    def to_dict(self) -> dict:
        return {
            "vehicle_id": self._vehicle_id, "owner_id": self._owner_id,
            "plate_letters": self._plate_letters, "plate_number": self._plate_number,
            "model": self._model, "colour": self._colour,
            "plate_picture": self._plate_picture, "car_picture": self._car_picture,
            "registered_at": dt_to_str(self._registered_at),
        }

    @staticmethod
    def from_dict(d: dict) -> "Vehicle":
        return Vehicle(d["vehicle_id"], d["owner_id"], d["plate_letters"], d["plate_number"],
                       d["model"], d["colour"], d["plate_picture"], d["car_picture"],
                       str_to_dt(d.get("registered_at")))
