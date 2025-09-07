#!/usr/bin/env python3
import sys
import os
import subprocess
import platform
import webbrowser
import threading
from pathlib import Path
from dash import Dash
from dash_app.components.layout.global_vars import (
    ORIGINAL_DARK, LIGHT_THEME, SOLARIZED_DARK, SOLARIZED_LIGHT, MONOKAI,
    DRACULA, NORD, GRUVBOX_DARK, GRUVBOX_LIGHT, ONE_DARK , ISAAC_THEME
)

# Add project root to PYTHONPATH
sys.path.append(str(Path(__file__).parent))

try:
    from dash_app.components.layout.global_vars import get_layout as get_default_layout
    from live_trading_dashboard.components.backtest import get_layout as get_trading_layout
    from dash_app.callbacks.callbacks import register_callbacks as register_default_callbacks
    from live_trading_dashboard.callbacks import register_callbacks as register_trading_callbacks
    from generate_custom_css import generate_css
except ImportError as e:
    print(f"Failed to import modules: {e}")
    sys.exit(1)

def kill_process_on_port(port):
    """Kill any process using the specified port."""
    system = platform.system()
    try:
        if system in ["Linux", "Darwin"]:
            result = subprocess.run(
                ["lsof", "-t", "-i", f":{port}"],
                capture_output=True,
                text=True
            )
            pids = result.stdout.strip().split("\n")
            for pid in pids:
                if pid:
                    subprocess.run(["kill", "-9", pid])
                    print(f"Killed process {pid} on port {port}")
        elif system == "Windows":
            result = subprocess.run(
                ["netstat", "-aon", "|", "findstr", f":{port}"],
                shell=True,
                capture_output=True,
                text=True
            )
            lines = result.stdout.strip().split("\n")
            for line in lines:
                if line:
                    pid = line.split()[-1]
                    subprocess.run(["taskkill", "/PID", pid, "/F"])
                    print(f"Killed process {pid} on port {port}")
        else:
            print(f"Unsupported OS: {system}")
    except subprocess.CalledProcessError as e:
        print(f"No process found on port {port} or error killing process: {e}")
    except Exception as e:
        print(f"Unexpected error while killing process on port {port}: {e}")

def save_theme(theme_name):
    """Save the selected theme to a file."""
    try:
        with open('last_theme.txt', 'w') as f:
            f.write(theme_name)
        print(f"Saved theme: {theme_name}")
    except Exception as e:
        print(f"Error saving theme: {e}")

def load_theme():
    """Load the last selected theme from a file."""
    try:
        if os.path.exists('last_theme.txt'):
            with open('last_theme.txt', 'r') as f:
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
        print(f"Error loading theme: {e}")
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
        ("One Dark", ONE_DARK)
    ]

    last_theme, last_theme_name = load_theme()
    
    if last_theme and last_theme_name:
        print(f"Last used theme: {last_theme_name}")
        print("Options:")
        print("1. Use last theme")
        print("2. Change theme")
        choice = input("Enter 1 or 2 (default is 1): ").strip()
        
        if choice == '2':
            print("Select a new style:")
            for i, (name, _) in enumerate(styles, 1):
                print(f"{i}. {name}")
            style_choice = input("Enter 1-10 (default is 1): ").strip()
            
            try:
                choice_idx = int(style_choice) - 1 if style_choice else 0
                if 0 <= choice_idx < len(styles):
                    selected_style = styles[choice_idx][1]
                    selected_name = styles[choice_idx][0]
                    print(f"Selected style: {selected_name}")
                    save_theme(selected_name)
                    return selected_style
                else:
                    print("Invalid choice, using last theme")
                    return last_theme
            except ValueError:
                print("Invalid input, using last theme")
                return last_theme
        else:
            print(f"Using last theme: {last_theme_name}")
            return last_theme
    else:
        print("No previous theme found. Select a style:")
        for i, (name, _) in enumerate(styles, 1):
            print(f"{i}. {name}")
        choice = input("Enter 1-10 (default is 1): ").strip()
        
        try:
            choice_idx = int(choice) - 1 if choice else 0
            if 0 <= choice_idx < len(styles):
                selected_style = styles[choice_idx][1]
                selected_name = styles[choice_idx][0]
                print(f"Selected style: {selected_name}")
                save_theme(selected_name)
                return selected_style
            else:
                print("Invalid choice, using default style: Original Dark")
                save_theme("Original Dark")
                return ORIGINAL_DARK
        except ValueError:
            print("Invalid input, using default style: Original Dark")
            save_theme("Original Dark")
            return ORIGINAL_DARK

def select_layout(selected_style):
    """Prompt user to select a layout."""
    print("Select a layout:")
    print("1. Trading Layout (port 8050)")
    print("2. Default Layout (port 8051)")
    choice = input("Enter 1 or 2 (default is 2): ").strip()
    
    if choice == '1':
        print("Selected Trading Layout (port 8050)")
        return get_trading_layout(), 8050, register_trading_callbacks
    print("Selected Default Layout (port 8051)")
    return get_default_layout(selected_style), 8051, register_default_callbacks

# Initialize Dash app
app = Dash(__name__, suppress_callback_exceptions=True, external_stylesheets=['/assets/custom_scrollbar.css'])

# Store the latest plot state
app.latest_plot = {'type': None, 'file': None, 'figure': None}

# Select style and layout
try:
    selected_style = select_style()
    generate_css(selected_style)
    css_path = os.path.join('assets', 'custom_scrollbar.css')
    if os.path.exists(css_path):
        print(f"CSS file found at {css_path}")
    else:
        print(f"CSS file not found at {css_path}")
    app.selected_style = selected_style
    layout, port, register_callbacks = select_layout(selected_style)
    kill_process_on_port(port)
    app.layout = layout
except Exception as e:
    print(f"Error setting layout: {e}")
    sys.exit(1)

# Register callbacks
try:
    register_callbacks(app)
except Exception as e:
    print(f"Error registering callbacks: {e}")
    sys.exit(1)

if __name__ == '__main__':
    try:
        def run_app():
            app.run(debug=False, port=port)
        
        threading.Thread(target=run_app, daemon=True).start()
        webbrowser.open(f'http://127.0.0.1:{port}')
        while True:
            pass
    except Exception as e:
        print(f"Error running Dash app on port {port}: {e}")
        sys.exit(1)