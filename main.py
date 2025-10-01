import sys
import os
import subprocess
import platform
import webbrowser
import threading
import time
import logging
import psutil
import re
from pathlib import Path
from functools import lru_cache

# Configure logging with verbose output
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logging.getLogger('watchdog').setLevel(logging.WARNING)
logging.getLogger('watchdog.observers.inotify').setLevel(logging.WARNING)

# Add flask_app directory to sys.path
flask_app_path = Path(__file__).parent / 'vectormt5' / 'flask_app'
sys.path.insert(0, str(flask_app_path))
if not (flask_app_path / 'mt5_app.py').exists():
    logging.error(f"mt5_app.py not found in {flask_app_path}")
    sys.exit(1)

try:
    from vectormt5.flask_app.mt5_app import app as mt5_app, get_mt5_layout, run_live_trading
    from dash_app.components.layout.global_vars import (
        get_layout as get_default_layout,
        ORIGINAL_DARK, LIGHT_THEME, SOLARIZED_DARK, SOLARIZED_LIGHT, MONOKAI,
        DRACULA, NORD, GRUVBOX_DARK, GRUVBOX_LIGHT, ONE_DARK, ISAAC_THEME
    )
    from dash_app.callbacks.callbacks import register_callbacks as register_default_callbacks
    from assets.generate_custom_css import generate_css
except ImportError as e:
    logging.error(f"Failed to import modules: {e}")
    sys.exit(1)

def safe_log(message):
    """Log messages safely, stripping non-ASCII characters on Windows."""
    if platform.system() == 'Windows':
        message = re.sub(r'[^\x00-\x7F]+', '', message)
    logging.info(message)

def kill_process_on_port(port: int, retries=3):
    """Kill processes on the specified port with retries."""
    system = platform.system()
    for attempt in range(1, retries + 1):
        try:
            if system == "Windows":
                result = subprocess.run(f"netstat -aon | findstr :{port}", shell=True, capture_output=True, text=True)
                pids = {line.split()[-1] for line in result.stdout.strip().splitlines() if line and line.split()[-1] != '0'}
                for pid in pids:
                    subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True)
                    safe_log(f"Killed process {pid} on port {port} (attempt {attempt})")
            time.sleep(0.5)  # Reduced delay for faster boot
            check = subprocess.run(f"netstat -aon | findstr :{port}", shell=True, capture_output=True, text=True)
            if not check.stdout.strip():
                safe_log(f"Port {port} cleared")
                return True
        except Exception as e:
            safe_log(f"Error killing process on port {port} (attempt {attempt}): {e}")
    safe_log(f"Failed to clear port {port} after {retries} attempts")
    return False

@lru_cache(maxsize=1)
def load_theme():
    """Load the last used theme from file, cached for performance."""
    theme_file = Path('assets') / 'last_theme.txt'
    try:
        if theme_file.exists():
            with theme_file.open('r') as f:
                theme_name = f.read().strip()
                theme_map = {
                    "Original Dark": ORIGINAL_DARK,
                    "Light Theme": LIGHT_THEME,
                    "Solarized Dark": SOLARIZED_DARK,
                    "Solarized Light": SOLARIZED_LIGHT,
                    "Monokai": MONOKAI,
                    "Dracula": DRACULA,
                    "Nord": NORD,
                    "Gruvbox Dark": GRUVBOX_DARK,
                    "Gruvbox Light": GRUVBOX_LIGHT,
                    "One Dark": ONE_DARK,
                    "Isaac Theme": ISAAC_THEME,
                }
                return theme_map.get(theme_name, ORIGINAL_DARK), theme_name
        return ORIGINAL_DARK, "Original Dark"
    except Exception as e:
        safe_log(f"Error loading theme: {e}")
        return ORIGINAL_DARK, "Original Dark"

def save_theme(theme_name: str):
    """Save the selected theme to file."""
    theme_file = Path('assets') / 'last_theme.txt'
    try:
        theme_file.parent.mkdir(exist_ok=True)
        with theme_file.open('w') as f:
            f.write(theme_name)
        safe_log(f"Saved theme: {theme_name}")
    except Exception as e:
        safe_log(f"Error saving theme: {e}")

def select_style():
    """Prompt user to select a theme, reusing cached theme if available."""
    styles = [
        ("Original Dark", ORIGINAL_DARK),
        ("Light Theme", LIGHT_THEME),
        ("Solarized Dark", SOLARIZED_DARK),
        ("Solarized Light", SOLARIZED_LIGHT),
        ("Monokai", MONOKAI),
        ("Dracula", DRACULA),
        ("Nord", NORD),
        ("Gruvbox Dark", GRUVBOX_DARK),
        ("Gruvbox Light", GRUVBOX_LIGHT),
        ("One Dark", ONE_DARK),
        ("Isaac Theme", ISAAC_THEME)
    ]
    last_theme, last_theme_name = load_theme()

    safe_log(f"Last used theme: {last_theme_name}")
    choice = input("Enter 1 to reuse last theme, 2 to change (default 1): ").strip()
    if choice == '2':
        for i, (name, _) in enumerate(styles, 1):
            safe_log(f"{i}. {name}")
        style_choice = input("Enter 1-11 (default 1): ").strip()
        try:
            idx = int(style_choice) - 1 if style_choice else 0
            if 0 <= idx < len(styles):
                selected_name, selected_style = styles[idx]
                save_theme(selected_name)
                return selected_style
        except ValueError:
            safe_log("Invalid input, using last theme")
    return last_theme

if __name__ == '__main__':
    start_time = time.time()
    safe_log("Starting application...")

    try:
        cpu_before = psutil.cpu_percent()
        mem_before = psutil.virtual_memory().percent
        safe_log(f"Pre-start metrics: CPU {cpu_before}% | Memory {mem_before}%")

        # Prompt for mode selection
        mode = input("Enter 'b' for backtesting or 'l' for live trading: ").strip().lower()
        port = 8052 if mode == 'l' else 8051

        if not kill_process_on_port(port):
            safe_log(f"Failed to start server on port {port}")
            sys.exit(1)

        selected_style = select_style()
        generate_css(selected_style)
        css_path = Path('assets') / 'custom_scrollbar.css'
        safe_log(f"CSS file {'found' if css_path.exists() else 'not found'} at {css_path}")

        # Configure Dash app based on mode
        mt5_app.selected_style = selected_style
        if mode == 'l':
            mt5_app.layout = get_mt5_layout(selected_style)  # Use dynamic MT5 layout with theme
        else:
            mt5_app.layout = get_default_layout(selected_style)
            register_default_callbacks(mt5_app)

        def run_app():
            mt5_app.server.run(debug=False, port=port)
            safe_log(f"Server stopped on port {port}")

        server_thread = threading.Thread(target=run_app, daemon=False)
        server_thread.start()
        webbrowser.open(f'http://127.0.0.1:{port}/dash/')
        safe_log(f"Application started in {time.time() - start_time:.2f} seconds")

        # Monitor resources
        try:
            while server_thread.is_alive():
                cpu_current = psutil.cpu_percent()
                mem_current = psutil.virtual_memory().percent
                safe_log(f"Running metrics: CPU {cpu_current}% | Memory {mem_current}%")
                time.sleep(10)
        except KeyboardInterrupt:
            safe_log("Shutting down server...")
            mt5_app.server.shutdown()
            server_thread.join()
            safe_log("Server shutdown complete")
    except Exception as e:
        safe_log(f"Error running app: {e}")
        if 'mt5_app' in locals():
            mt5_app.server.shutdown()
        sys.exit(1)