from dash import dcc, html, Input, Output, State
import json
import os
import traceback
from pathlib import Path
import logging
from ..config.paths import CONFIG_LOG_FILE, CONFIG_DIR

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(CONFIG_LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Define color scheme for better visibility
COLORS = {
    'background': '#1A1A1A',  # Dark gray background
    'text': '#FFFFFF',        # White text
    'accent': '#2C2C2C',      # Slightly lighter gray for inputs
    'border': '1px solid #FFFFFF'  # Gray border
}

# Utility functions for config flattening/unflattening
def flatten_config(config, prefix=''):
    """Flatten a nested config dictionary into a single-level dictionary."""
    flat_config = {}
    for key, value in config.items():
        new_key = f"{prefix}{key}" if prefix else key
        if isinstance(value, dict):
            flat_config.update(flatten_config(value, f"{new_key}."))
        else:
            flat_config[new_key] = value
    return flat_config

def unflatten_config(flat_config):
    """Convert a flattened config dictionary back to a nested structure."""
    config = {}
    for key, value in flat_config.items():
        parts = key.split('.')
        current = config
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        current[parts[-1]] = value
    return config

def register_callback(app):
    """Register dash callbacks for the config editor."""
    @app.callback(
        Output('config-editor', 'children'),
        Input('config-dropdown', 'value'),
        prevent_initial_call=False
    )
    def update_config_editor(config_file):
        """Update the config editor with input fields for the selected config file."""
        if not config_file:
            logger.warning("No config file selected")
            return html.P("No config selected", style={'color': '#FF5555'})

        config_path = Path(CONFIG_DIR) / f"{config_file}.json"
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            logger.info(f"Loaded config from {config_path}")
        except FileNotFoundError:
            logger.error(f"Config file not found: {config_path}")
            return html.P(f"Config file {config_file} not found", style={'color': '#FF5555'})
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON in {config_path}")
            return html.P(f"Invalid JSON in {config_file}", style={'color': '#FF5555'})
        except Exception as e:
            logger.error(f"Failed to load config {config_file}: {e}")
            return html.P(f"Error loading config: {e}", style={'color': '#FF5555'})

        flat_config = flatten_config(config)
        inputs = []
        for key, value in flat_config.items():
            input_id = f"config-input-{key}"
            label_style = {'color': COLORS['text'], 'margin-right': '10px', 'width': '30%', 'display': 'inline-block'}
            input_style = {
                'width': '65%',
                'backgroundColor': COLORS['accent'],
                'color': COLORS['text'],
                'border': COLORS['border'],
                'padding': '5px',
                'margin-bottom': '5px'
            }

            if isinstance(value, bool):
                inputs.append(
                    html.Div([
                        html.Label(key, style=label_style),
                        dcc.Checklist(
                            id=input_id,
                            options=[{'label': 'Enabled', 'value': True}],
                            value=[True] if value else [],
                            style={'display': 'inline-block', 'color': COLORS['text']}
                        )
                    ], style={'margin': '5px 0'})
                )
            elif isinstance(value, (int, float)):
                inputs.append(
                    html.Div([
                        html.Label(key, style=label_style),
                        dcc.Input(
                            id=input_id,
                            type='number',
                            value=value,
                            style=input_style
                        )
                    ], style={'margin': '5px 0'})
                )
            elif isinstance(value, (list, dict)):
                try:
                    json_value = json.dumps(value, indent=2, ensure_ascii=False)
                except TypeError:
                    json_value = str(value)
                inputs.append(
                    html.Div([
                        html.Label(key, style=label_style),
                        dcc.Textarea(
                            id=input_id,
                            value=json_value,
                            style={'width': '65%', 'height': '100px', 'backgroundColor': COLORS['accent'], 'color': COLORS['text'], 'border': COLORS['border']},
                            placeholder="Edit as JSON"
                        )
                    ], style={'margin': '5px 0'})
                )
            else:
                inputs.append(
                    html.Div([
                        html.Label(key, style=label_style),
                        dcc.Input(
                            id=input_id,
                            type='text',
                            value=str(value),
                            style=input_style
                        )
                    ], style={'margin': '5px 0'})
                )

        return html.Div(inputs)

    @app.callback(
        Output('save-config-status', 'children'),
        Input('save-config-button', 'n_clicks'),
        State('config-save-name', 'value'),
        State('config-editor', 'children'),
        prevent_initial_call=True
    )
    def save_config(n_clicks, config_name, editor_children):
        """Save the edited config to a new file."""
        if not n_clicks or not config_name:
            return html.P("Enter a config name and click Save", style={'color': COLORS['text']})

        if not config_name.endswith('.json'):
            config_name += '.json'

        config_path = Path(CONFIG_DIR) / config_name
        try:
            flat_config = {}
            for child in editor_children.get('props', {}).get('children', []):
                input_props = child.get('props', {}).get('children', [{}])[1].get('props', {})
                input_id = input_props.get('id', '')
                value = input_props.get('value', None)
                if input_id.startswith('config-input-'):
                    key = input_id.replace('config-input-', '')
                    if isinstance(value, (int, float)):
                        flat_config[key] = value
                    elif isinstance(value, list):  # Checklist for booleans
                        flat_config[key] = bool(value)
                    elif isinstance(value, str):
                        try:
                            # Try to parse as JSON for lists/dicts
                            parsed_value = json.loads(value)
                            flat_config[key] = parsed_value
                        except json.JSONDecodeError:
                            flat_config[key] = value

            config = unflatten_config(flat_config)
            os.makedirs(config_path.parent, exist_ok=True)
            with open(config_path, 'w') as f:
                json.dump(config, f, indent=4)
            logger.info(f"Saved config to {config_path}")
            return html.P(f"Config saved as {config_name}", style={'color': '#55FF55'})
        except Exception as e:
            logger.error(f"Failed to save config {config_name}: {e}\n{traceback.format_exc()}")
            return html.P(f"Error saving config: {e}", style={'color': '#FF5555'})