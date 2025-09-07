from pathlib import Path

INPUT_SHARED_DIR = Path("/home/madbob10/shared_folder/shared/OHLC_Export").expanduser()
SIGNALS_DIR = INPUT_SHARED_DIR / "signals"
CONFIG_DIR = Path("dash_app/config")
CONFIG_PATH = CONFIG_DIR / "config.json"
RESULTS_DIR = Path("dash_app/results")

INPUT_SHARED_DIR.mkdir(parents=True, exist_ok=True)
SIGNALS_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)