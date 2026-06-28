"""Application configuration and paths."""

import os

# Base directory is the parent of app/
APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(APP_DIR, 'data')
DB_PATH = os.path.join(DATA_DIR, 'dnevnici.db')

# Ensure data directory exists
os.makedirs(DATA_DIR, exist_ok=True)

# Temperature defaults
DEFAULT_FRIDGE_MIN = 2.0
DEFAULT_FRIDGE_MAX = 5.0
DEFAULT_FREEZER_MIN = -18.0
DEFAULT_FREEZER_MAX = -15.0

# Recording times
MORNING_TIME = "10:00"
EVENING_TIME = "18:00"

# App info
APP_TITLE = "Dnevnici — НАССР Дневници"
APP_VERSION = "1.0.0"
