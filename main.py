import sys
import os
import subprocess
import platform
import webbrowser
import threading
imports = ['sys', 'os', 'subprocess', 'platform', 'webbrowser', 'threading', 'time', 'Path', 'Flask', 'BaseDash', 'ORIGINAL_DARK', 'LIGHT_THEME', 'SOLARIZED_DARK', 'SOLARIZED_LIGHT', 'MONOKAI', 'DRACULA', 'NORD', 'GRUVBOX_DARK', 'GRUVBOX_LIGHT', 'ONE_DARK', 'ISAAC_THEME', 're', 'psutil', 'get_default_layout', 'register_default_callbacks', 'generate_css', 'Any', 'Optional']
import time
from pathlib import Path
from flask import Flask
from dash import Dash as BaseDash
from dash_app.components.layout.global_vars import (
    ORIGINAL_DARK, LIGHT_THEME, SOLARIZED_DARK, SOLARIZED_LIGHT, MONOKAI,
    DRACULA, NORD, GRUVBOX_DARK, GRUVBOX_LIGHT, ONE_DARK, ISAAC_THEME
)
import re
import psutil

# Ensure project root is on PYTHONPATH
sys.path.append(str(Path(__file__).parent))

try:
    from dash_app.components.layout.global_vars import get_layout as get_default_layout
    from dash_app.callbacks.callbacks import register_callbacks as register_default_callbacks
    from assets.generate_custom_css import generate_css
except ImportError as e:
    print(f"Failed to import modules: {e}")
    sys.exit(1)

# ----------------------------
# Utilities
# ----------------------------

def safe_log(message):
    """Log message, stripping non-ASCII chars on Windows to avoid encoding errors."""
    if platform.system() == 'Windows':
        message = re.sub(r'[^\x00-\x7F]+', '', message)  # ASCII-only for Windows cp1252
    print(message)  # Replace with logging.info if using logging module

def kill_process_on_port(port: int, retries=3):
    """Kill any process using the specified port with retries, skipping PID 0."""
    system = platform.system()
    for attempt in range(1, retries + 1):
        try:
            if system in ["Linux", "Darwin"]:
                result = subprocess.run(
                    ["lsof", "-t", "-i", f":{port}"],
                    capture_output=True,
                    text=True
                )
                for pid in result.stdout.strip().splitlines():
                    if pid:
                        subprocess.run(["kill", "-9", pid])
                        safe_log(f"Killed process {pid} on port {port} (attempt {attempt})")
            elif system == "Windows":
                result = subprocess.run(
                    f"netstat -aon | findstr :{port}",
                    shell=True,
                    capture_output=True,
                    text=True
                )
                for line in result.stdout.strip().splitlines():
                    if line:
                        pid = line.split()[-1]
                        if pid != '0':  # Skip system PID
                            subprocess.run(["taskkill", "/PID", pid, "/F"])
                            safe_log(f"Killed process {pid} on port {port} (attempt {attempt})")
            time.sleep(1)  # Brief delay to avoid race conditions
            # Verify port cleared
            check = subprocess.run(
                f"netstat -aon | findstr :{port}" if system == "Windows" else ["lsof", "-t", "-i", f":{port}"],
                shell=system == "Windows",
                capture_output=True
            )
            if not check.stdout.strip():
                break
        except Exception as e:
            safe_log(f"Error killing on port {port} (attempt {attempt}): {e}")

def save_theme(theme_name: str):
    """Save the selected theme to a file in assets directory."""
    theme_file = os.path.join('assets', 'last_theme.txt')
    try:
        with open(theme_file, 'w') as f:
            f.write(theme_name)
        safe_log(f"Saved theme: {theme_name}")
    except Exception as e:
        safe_log(f"Error saving theme: {e}")

def load_theme():
    """Load the last selected theme from a file in assets directory."""
    theme_file = os.path.join('assets', 'last_theme.txt')
    try:
        if os.path.exists(theme_file):
            with open(theme_file, 'r') as f:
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
                return theme_map.get(theme_name), theme_name
        return None, None
    except Exception as e:
        safe_log(f"Error loading theme: {e}")
        return None, None

def select_style():
    """Prompt user to select a style or use the last theme."""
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

    if last_theme and last_theme_name:
        safe_log(f"Last used theme: {last_theme_name}")
        choice = input("Enter 1 to reuse last theme, 2 to change (default 1): ").strip()
        if choice == '2':
            for i, (name, _) in enumerate(styles, 1):
                safe_log(f"{i}. {name}")
            style_choice = input("Enter 1-12 (default 1): ").strip()
            try:
                idx = int(style_choice) - 1 if style_choice else 0
                if 0 <= idx < len(styles):
                    selected_name, selected_style = styles[idx]
                    save_theme(selected_name)
                    return selected_style
            except ValueError:
                pass
            safe_log("Invalid input, using last theme")
            return last_theme
        else:
            return last_theme
    else:
        safe_log("No previous theme found. Select a style:")
        for i, (name, _) in enumerate(styles, 1):
            safe_log(f"{i}. {name}")
        choice = input("Enter 1-12 (default 1): ").strip()
        try:
            idx = int(choice) - 1 if choice else 0
            if 0 <= idx < len(styles):
                selected_name, selected_style = styles[idx]
                save_theme(selected_name)
                return selected_style
        except ValueError:
            pass
        safe_log("Invalid input, using default: Original Dark")
        save_theme("Original Dark")
        return ORIGINAL_DARK

# ----------------------------
# Custom Dash subclass
# ----------------------------

from typing import Any, Optional

class CustomDash(BaseDash):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.latest_plot = {'type': None, 'file': None, 'figure': None}
        self.selected_style: Optional[Any] = None

# ----------------------------
# App initialization
# ----------------------------

flask_app = Flask(__name__)
app = CustomDash(
    __name__,
    server=flask_app,
    url_base_pathname='/dash/',
    suppress_callback_exceptions=True,
    external_stylesheets=['/assets/custom_scrollbar.css']
)

# ----------------------------
# Flask routes
# ----------------------------

@flask_app.route('/')
def index():
    return "Welcome to the Flask backend. Access the Dash app at <a href='/dash/'>/dash/</a>"

# ----------------------------
# Entrypoint
# ----------------------------

if __name__ == '__main__':
    try:
        # Monitor system resources
        cpu_before = psutil.cpu_percent()
        mem_before = psutil.virtual_memory().percent
        safe_log(f"Pre-start metrics: CPU {cpu_before}% | Memory {mem_before}%")
        
        selected_style = select_style()
        generate_css(selected_style)
        css_path = os.path.join('assets', 'custom_scrollbar.css')
        safe_log(f"CSS file {'found' if os.path.exists(css_path) else 'not found'} at {css_path}")
        app.selected_style = selected_style
        layout = get_default_layout(selected_style)
        port = 8051
        kill_process_on_port(port)
        app.layout = layout

        register_default_callbacks(app)

        def run_app():
            flask_app.run(debug=False, port=port)

        threading.Thread(target=run_app, daemon=True).start()
        webbrowser.open(f'http://127.0.0.1:{port}/dash/')
        while True:
            time.sleep(1)
    except Exception as e:
        safe_log(f"Error running Flask app on port {port}: {e}")
        sys.exit(1)