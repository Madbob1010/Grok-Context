import sys
import os
import subprocess
import platform
import webbrowser
import threading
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
from typing import Optional

sys.path.append(str(Path(__file__).parent))

try:
    from dash_app.components.layout.global_vars import get_layout as get_default_layout
    from dash_app.callbacks.callbacks import register_callbacks as register_default_callbacks
    from assets.generate_custom_css import generate_css
except ImportError as e:
    print(f"Failed to import modules: {e}")
    sys.exit(1)

def safe_log(message):
    if platform.system() == 'Windows':
        message = re.sub(r'[^\x00-\x7F]+', '', message)
    print(message)

def kill_process_on_port(port: int, retries=3):
    system = platform.system()
    for attempt in range(1, retries + 1):
        try:
            if system in ["Linux", "Darwin"]:
                result = subprocess.run(["lsof", "-t", "-i", f":{port}"], capture_output=True, text=True)
                for pid in result.stdout.strip().splitlines():
                    if pid:
                        subprocess.run(["kill", "-9", pid])
                        safe_log(f"Killed process {pid} on port {port} (attempt {attempt})")
            elif system == "Windows":
                result = subprocess.run(f"netstat -aon | findstr :{port}", shell=True, capture_output=True, text=True)
                for line in result.stdout.strip().splitlines():
                    if line:
                        pid = line.split()[-1]
                        if pid != '0':
                            subprocess.run(["taskkill", "/PID", pid, "/F"])
                            safe_log(f"Killed process {pid} on port {port} (attempt {attempt})")
            time.sleep(1)
            check = subprocess.run(f"netstat -aon | findstr :{port}" if system == "Windows" else ["lsof", "-t", "-i", f":{port}"], shell=system == "Windows", capture_output=True)
            if not check.stdout.strip():
                break
        except Exception as e:
            safe_log(f"Error killing on port {port} (attempt {attempt}): {e}")

def save_theme(theme_name: str):
    theme_file = os.path.join('assets', 'last_theme.txt')
    try:
        with open(theme_file, 'w') as f:
            f.write(theme_name)
        safe_log(f"Saved theme: {theme_name}")
    except Exception as e:
        safe_log(f"Error saving theme: {e}")

def load_theme():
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
            style_choice = input("Enter 1-11 (default 1): ").strip()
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
        choice = input("Enter 1-11 (default 1): ").strip()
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

class CustomDash(BaseDash):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.latest_plot = {'type': None, 'file': None, 'figure': None}
        self.selected_style: Optional[dict] = None

if __name__ == '__main__':
    try:
        cpu_before = psutil.cpu_percent()
        mem_before = psutil.virtual_memory().percent
        safe_log(f"Pre-start metrics: CPU {cpu_before}% | Memory {mem_before}%")
        
        # Prompt for mode selection
        mode = input("Enter 'b' for backtesting or 'l' for live trading: ").strip().lower()
        port = 8052 if mode == 'l' else 8051

        kill_process_on_port(port)

        if mode == 'l':
            # Launch MT5 live trading app in a subprocess
            mt5_script = r"C:\Users\Jamie\dash\vectormt5\flask_app\mt5_app.py"
            if os.path.exists(mt5_script):
                subprocess.Popen(["python", mt5_script])
                webbrowser.open(f'http://127.0.0.1:{port}/dash/')
            else:
                safe_log(f"MT5 script not found at {mt5_script}")
        else:
            # Launch main backtesting app
            selected_style = select_style()
            generate_css(selected_style)
            css_path = os.path.join('assets', 'custom_scrollbar.css')
            safe_log(f"CSS file {'found' if os.path.exists(css_path) else 'not found'} at {css_path}")
            app = CustomDash(__name__)
            app.selected_style = selected_style
            layout = get_default_layout(selected_style)
            app.layout = layout

            register_default_callbacks(app)

            def run_app():
                app.server.run(debug=False, port=port)
                safe_log(f"Server stopped on port {port}")

            server_thread = threading.Thread(target=run_app, daemon=False)
            server_thread.start()
            webbrowser.open(f'http://127.0.0.1:{port}/dash/')

            # Monitor resources and allow graceful shutdown
            try:
                while server_thread.is_alive():
                    cpu_current = psutil.cpu_percent()
                    mem_current = psutil.virtual_memory().percent
                    safe_log(f"Running metrics: CPU {cpu_current}% | Memory {mem_current}%")
                    time.sleep(10)
            except KeyboardInterrupt:
                safe_log("Shutting down server...")
                app.server.shutdown()
                server_thread.join()
                safe_log("Server shutdown complete")

    except Exception as e:
        safe_log(f"Error running app: {e}")
        if 'app' in locals():
            app.server.shutdown()
        sys.exit(1)