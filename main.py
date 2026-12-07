"""
Campus Parking Management System - Phase 3 code prototype
SCS251 Fundamentals of Software Engineering, Team T15

Run:  python main.py
"""
import os
import sys

# Lets "python main.py" work from any folder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
from app import App, seed_demo_data
from repository.repository import JsonRepository
from services.clock import SystemClock
from services.notifier import SimulatedNotifier
from services.payment_gateway import SimulatedGateway
from views.main_view import MainView


def main() -> None:
    data_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), config.DATA_FILE)
    repo = JsonRepository(data_file)
    seed_demo_data(repo)
    app = App(repo, SystemClock(), SimulatedNotifier(), SimulatedGateway())
    try:
        MainView(app).run()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
    finally:
        repo.save()


if __name__ == "__main__":
    main()
