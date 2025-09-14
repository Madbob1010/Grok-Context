# dash_app/config/paths.py
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE_DIR, "data/csv_files")
RESULTS_DIR = os.path.join("results")
PLOTS_DIR = os.path.join("plots")
CONFIG_DIR = os.path.join("settings")
SHARED_DIR = os.path.join("\\\\wsl.localhost\\Ubuntu\\mnt\\shared_folder") # Adjust this path as needed for your environment
CONFIG_LOG_FILE = os.path.join(DATA_DIR, "config.log")
