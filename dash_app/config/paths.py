import os

BASE_DIR = os.path.expanduser("~/dash")  # Resolves to /home/madbob10/dash on Ubuntu
DATA_DIR = os.path.join(BASE_DIR, "data", "csv_files")
RESULTS_DIR = os.path.join(BASE_DIR, "data", "results")
PLOTS_DIR = os.path.join(BASE_DIR, "data", "plots")
CONFIG_DIR = os.path.join(BASE_DIR, "settings")
CONFIG_LOG_FILE = os.path.join(DATA_DIR, "config.log")