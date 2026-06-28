"""Dnevnici — НАССР Дневници (Портативно приложение за Windows)

Портално приложение за следене на температурен контрол на охладителна техника
и други НАССР дневници. Всички данни се съхраняват в папка data/ за лесно
копиране на флашка.
"""

import sys
import os

# Ensure we can import from the app directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import init_db
from app.gui.app import DnevniciApp


def main():
    """Initialize database and launch the application."""
    # Initialize database (creates tables if needed)
    init_db()
    
    # Launch GUI
    app = DnevniciApp()
    app.run()


if __name__ == "__main__":
    main()
