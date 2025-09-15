import os
from pathlib import Path
from dash_app.config.paths import BASE_DIR, DATA_DIR, RESULTS_DIR, PLOTS_DIR , CONFIG_DIR

# Define BASE_DIR relative to settings.py (Dash/dash_app/config -> Dash)
BASE_DIR = Path(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA_DIR = BASE_DIR / "data/csv_files"
RESULTS_DIR = BASE_DIR / "data/results"
PLOTS_DIR = BASE_DIR / "data/plots"
CONFIG_DIR = BASE_DIR / "settings"

# Create directories if they don't exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
PLOTS_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_DIR.mkdir(parents=True, exist_ok=True)

# Plot settings
PLOT_TEMPLATE = "plotly_dark"
PLOT_HEIGHT = 600
PLOT_WIDTH = 900