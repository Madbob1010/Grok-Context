# dash_app/config/paths.py
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE_DIR, "data/csv_files")
RESULTS_DIR = os.path.join("data/results")
PLOTS_DIR = os.path.join("data/plots")
CONFIG_DIR = os.path.join("settings")
CONFIG_LOG_FILE = os.path.join(DATA_DIR, "config.log")

