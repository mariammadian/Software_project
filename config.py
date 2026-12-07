"""
Business rules and values the team set as project owner (Phase 1, Section 5.3).

All the numbers live here, so changing a fee or a limit never means
touching the logic code (Open/Closed principle).
"""

# FR1: a user can register at most 2 vehicles
MAX_VEHICLES_PER_USER = 2

# FR10: a permit is valid for 150 days (1 semester) from the payment date
PERMIT_VALIDITY_DAYS = 150

# FR5: reminder emails are sent 7 days before expiry and on the expiry day
REMINDER_DAYS_BEFORE_EXPIRY = 7

# FR9: a fine is due 14 days after it is recorded
FINE_DUE_DAYS = 14

# FR8: only the driver may be in the car
MAX_PEOPLE_IN_CAR = 1

# NFR2 (iv): lock an account for 15 minutes after 5 failed logins
MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15

# FR10: permit fees in EGP, set by the team (the scenario doesn't define them)
PERMIT_FEES_EGP = {
    "STUDENT": 1500.0,
    "FACULTY": 1000.0,
}

# FR9: the fine schedule in EGP, set by the team for the university
DEFAULT_FINE_SCHEDULE_EGP = {
    "Parking without a valid permit": 500.0,
    "Parking in a restricted zone": 300.0,
    "Blocking another vehicle": 250.0,
    "Parking in a disabled space": 1000.0,
}

# Where the JSON data file is saved
DATA_FILE = "data/parking_data.json"
