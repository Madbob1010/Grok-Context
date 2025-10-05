import os

BASE_DIR = os.path.join(os.path.expanduser("~"), "dash")
DATA_DIR = os.path.join(BASE_DIR, "data", "csv_files")
HISTORY_DIR = os.path.join(BASE_DIR, "data", "history")
RESULTS_DIR = os.path.join(BASE_DIR, "data", "results")
PLOTS_DIR = os.path.join(BASE_DIR, "data", "plots")
CONFIG_DIR = os.path.join(BASE_DIR, "settings")
CONFIG_LOG_FILE = os.path.join(DATA_DIR, "config.log")
FLASK_APP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vectormt5', 'flask_app')