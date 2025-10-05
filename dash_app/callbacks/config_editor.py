from dash import dcc, html, Input, Output, State, ctx, MATCH, ALL
import json
import os
import traceback
from pathlib import Path
import logging
from ..config.paths import CONFIG_LOG_FILE, CONFIG_DIR

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(CONFIG_LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

CONFIG_PATH = Path(CONFIG_DIR) / "config.json"

def indicator_block(name, indicator_def, prefix, current_data=None, selected_style=None):
    COLORS = selected_style['COLORS'] if selected_style else {
        'background': '#1A1A1A',
        'text': '#FFFFFF',
        'accent': '#2C2C2C',
        'border': '1px solid #FFFFFF'
    }
    box_style = {
        'border': COLORS['border'],
        'backgroundColor': COLORS['accent'],
        'padding': '10px',
        'margin': '4px',
        'minWidth': 0,
        'overflowY': 'auto',  # Enable scrolling if content overflows
        'scrollbarWidth': 'thin',  # Thin scrollbar
        'scrollbarColor': f'{COLORS["accent"]} {COLORS["background"]}'  # Themed scrollbar
    }
    label_style = {
        'color': COLORS['text'],
        'display': 'block',
        'marginBottom': '4px',
        'fontWeight': 'bold'
    }
    input_style = {
        'width': '100%',
        'marginBottom': '8px',
        'color': COLORS['text'],
        'backgroundColor': COLORS['background'],
        'border': COLORS['border'],
        'padding': '5px',
        'boxSizing': 'border-box'
    }

    components: list = [html.H5(name, style={'color': COLORS['text'], 'marginTop': 0})]

    # Dynamically handle all parameters from indicator_def
    for param, val in indicator_def.get("params", {}).items():
        actual_val = current_data.get("params", {}).get(param, val) if current_data else val
        components.extend([
            html.Label(f"{param}", style=label_style),
            dcc.Input(
                id={'type': 'param', 'role': prefix, 'ind': name, 'param': param},
                type='text',
                value=str(actual_val),
                style=input_style
            )
        ])

    # Add source and condition template fields, handling all indicators
    components.extend([
        html.Label("Source", style=label_style),
        dcc.Input(
            id={'type': 'source', 'role': prefix, 'ind': name},
            type='text',
            value=current_data.get("source", indicator_def.get("source", "")) if current_data else indicator_def.get("source", ""),
            style=input_style
        ),
        html.Label("Condition Template", style=label_style),

        # Determine which key to pull: condition_template_entry or condition_template_exit
        dcc.Input(
            id={'type': 'condition', 'role': prefix, 'ind': name},
            type='text',
            value=(
                current_data.get("condition_template") or
                indicator_def.get(f"condition_template_{prefix}", "")
            ) if current_data else indicator_def.get(f"condition_template_{prefix}", ""),
            style={**input_style, 'height': '60px'}
        )
    ])

    return html.Div(components, style=box_style)

def normalize_param_value(val):
    import json
    try:
        parsed = json.loads(val) if isinstance(val, str) else val
        if isinstance(parsed, list):
            return [float(x) if "." in str(x) else int(x) for x in parsed]
        return [float(parsed), float(parsed), 1.0] if "." in str(parsed) else [int(parsed), int(parsed), 1]
    except:
        return [float(val), float(val), 1.0] if "." in str(val) else [int(val), int(val), 1]

def register_callback(app):
    @app.callback(
        Output('config-editor', 'children'),
        Input('config-dropdown', 'value'),
        prevent_initial_call=False
    )
    def update_editor(config_file):
        selected_style = getattr(app, 'selected_style', None)
        COLORS = selected_style['COLORS'] if selected_style else {
            'background': '#1A1A1A',
            'text': '#FFFFFF',
            'accent': '#2C2C2C',
            'border': '1px solid #FFFFFF'
        }
        if not config_file:
            return html.P("No config file selected", style={'color': COLORS['text']})

        try:
            with open(Path(CONFIG_DIR) / f"{config_file}.json") as f:
                strategy = json.load(f)
            with open(CONFIG_PATH) as f:
                master = json.load(f)

            indicators = master["indicators"]
            entry_names = [d["name"] for d in strategy.get("entry_indicators", [])]
            exit_names = [d["name"] for d in strategy.get("exit_indicators", [])]

            return html.Div([
                html.H3("Entry Indicators", style={'color': COLORS['text']}),
                dcc.Checklist(
                    id='entry-checklist',
                    options=[{'label': name, 'value': name} for name in indicators.keys()],
                    value=entry_names,
                    labelStyle={'display': 'inline-block', 'marginRight': '12px', 'color': COLORS['text']}
                ),
                html.Div(id='entry-details', style={
                    'display': 'grid',
                    'gridTemplateColumns': 'repeat(10, 1fr)',
                    'gap': '12px',
                    'marginTop': '20px',
                    'overflowY': 'auto',  # Enable scrolling if content overflows
                    'scrollbarWidth': 'thin',  # Thin scrollbar
                    'scrollbarColor': f'{COLORS["accent"]} {COLORS["background"]}'  # Themed scrollbar
                }),

                html.H3("Exit Indicators", style={'color': COLORS['text'], 'marginTop': '40px'}),
                dcc.Checklist(
                    id='exit-checklist',
                    options=[{'label': name, 'value': name} for name in indicators.keys()],
                    value=exit_names,
                    labelStyle={'display': 'inline-block', 'marginRight': '12px', 'color': COLORS['text']}
                ),
                html.Div(id='exit-details', style={
                    'display': 'grid',
                    'gridTemplateColumns': 'repeat(10, 1fr)',
                    'gap': '12px',
                    'marginTop': '20px',
                    'overflowY': 'auto',  # Enable scrolling if content overflows
                    'scrollbarWidth': 'thin',  # Thin scrollbar
                    'scrollbarColor': f'{COLORS["accent"]} {COLORS["background"]}'  # Themed scrollbar
                })
            ])
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return html.P(f"Error: {e}", style={'color': COLORS['text']})

    @app.callback(
        Output('entry-details', 'children'),
        Input('entry-checklist', 'value'),
        State('config-dropdown', 'value')
    )
    def render_entry_blocks(selected, config_file):
        selected_style = getattr(app, 'selected_style', None)
        COLORS = selected_style['COLORS'] if selected_style else {
            'background': '#1A1A1A',
            'text': '#FFFFFF',
            'accent': '#2C2C2C',
            'border': '1px solid #FFFFFF'
        }
        try:
            with open(CONFIG_PATH) as f:
                indicators = json.load(f)["indicators"]
            current = {}
            if config_file:
                with open(Path(CONFIG_DIR) / f"{config_file}.json") as f:
                    current_config = json.load(f)
                    current = {d["name"]: d for d in current_config.get("entry_indicators", [])}

            return [indicator_block(name, indicators[name], "entry", current.get(name, {}), selected_style) for name in selected]
        except Exception as e:
            return html.P(f"Error: {e}", style={'color': COLORS['text']})

    @app.callback(
        Output('exit-details', 'children'),
        Input('exit-checklist', 'value'),
        State('config-dropdown', 'value')
    )
    def render_exit_blocks(selected, config_file):
        selected_style = getattr(app, 'selected_style', None)
        COLORS = selected_style['COLORS'] if selected_style else {
            'background': '#1A1A1A',
            'text': '#FFFFFF',
            'accent': '#2C2C2C',
            'border': '1px solid #FFFFFF'
        }
        try:
            with open(CONFIG_PATH) as f:
                indicators = json.load(f)["indicators"]
            current = {}
            if config_file:
                with open(Path(CONFIG_DIR) / f"{config_file}.json") as f:
                    current_config = json.load(f)
                    current = {d["name"]: d for d in current_config.get("exit_indicators", [])}

            return [indicator_block(name, indicators[name], "exit", current.get(name, {}), selected_style) for name in selected]
        except Exception as e:
            return html.P(f"Error: {e}", style={'color': COLORS['text']})

    @app.callback(
        Output('save-config-status', 'children'),
        Input('save-config-button', 'n_clicks'),
        State('config-save-name', 'value'),
        State('entry-checklist', 'value'),
        State('exit-checklist', 'value'),
        State({'type': 'param', 'role': ALL, 'ind': ALL, 'param': ALL}, 'id'),
        State({'type': 'param', 'role': ALL, 'ind': ALL, 'param': ALL}, 'value'),
        State({'type': 'source', 'role': ALL, 'ind': ALL}, 'id'),
        State({'type': 'source', 'role': ALL, 'ind': ALL}, 'value'),
        State({'type': 'condition', 'role': ALL, 'ind': ALL}, 'id'),
        State({'type': 'condition', 'role': ALL, 'ind': ALL}, 'value'),
        prevent_initial_call=True
    )
    def save_strategy(n_clicks, save_name, entry_inds, exit_inds,
                      param_ids, param_values,
                      source_ids, source_values,
                      condition_ids, condition_values):
        selected_style = getattr(app, 'selected_style', None)
        COLORS = selected_style['COLORS'] if selected_style else {
            'background': '#1A1A1A',
            'text': '#FFFFFF',
            'accent': '#2C2C2C',
            'border': '1px solid #FFFFFF'
        }

        if not save_name:
            return html.P("Please enter a name before saving.", style={'color': COLORS['text']})

        save_path = Path(CONFIG_DIR) / (save_name if save_name.endswith('.json') else f"{save_name}.json")
        try:
            with open(CONFIG_PATH) as f:
                master_config = json.load(f)
            base = master_config["indicators"]

            config_out = {
                "entry_indicators": [],
                "exit_indicators": [],
                "rsi_threshold": [45, 55, 5],  # Default fallback
                "lstm": {
                    "lookback": [20, 40, 10],
                    "epochs": [100, 200, 50],
                    "batch_size": [32, 64, 16]
                },
                "plotting": {
                    "template": "plotly",
                    "height": 800,
                    "width": 1200
                },
                "paths": {
                    "data_dir": "data/csv_files",
                    "results_dir": "data/results",
                    "plots_dir": "data/plots"
                },
                "log_level": "INFO",
                "multiprocessing_timeout": 300
            }

            indicator_data = {}
            for id_obj, val in zip(param_ids, param_values):
                role = id_obj['role']
                name = id_obj['ind']
                param = id_obj['param']
                parsed_val = normalize_param_value(val)


                # Fix RSI param key
                if name == "RSI" and param == "timeperiod":
                    param = "length"

                indicator_data.setdefault(role, {}).setdefault(name, {}).setdefault("params", {})[param] = parsed_val

            for id_obj, val in zip(source_ids, source_values):
                role = id_obj['role']
                name = id_obj['ind']
                indicator_data.setdefault(role, {}).setdefault(name, {})
                indicator_data[role][name]["source"] = val

            for id_obj, val in zip(condition_ids, condition_values):
                role = id_obj['role']
                name = id_obj['ind']
                indicator_data.setdefault(role, {}).setdefault(name, {})
                indicator_data[role][name]["condition_template"] = val

            for role, selected in [("entry", entry_inds), ("exit", exit_inds)]:
                for name in selected:
                    base_def = base.get(name, {})
                    override = indicator_data.get(role, {}).get(name, {})
                    block = {
                        "name": name,
                        "function": base_def.get("function"),
                        "params": override.get("params", {}),
                        "source": override.get("source", base_def.get("source", "")),
                        "condition_template": override.get("condition_template", base_def.get(f"condition_template_{role}", "")),
                        "type": role,
                        "plot": base_def.get("plot", False)
                    }
                    # Inject output_names if available
                    if "output_names" in base_def:
                        block["output_names"] = base_def["output_names"]

                    config_out[f"{role}_indicators"].append(block)

            # Add required top-level values like rsi_threshold, etc.
            all_selected_inds = set(entry_inds + exit_inds)
            for ind_name in all_selected_inds:
                required = base.get(ind_name, {}).get("requires", {})
                for key, val in required.items():
                    config_out[key] = val

            with open(save_path, "w") as f:
                json.dump(config_out, f, indent=2)

            return html.P(f"✔️ Config saved as {save_path.name}", style={'color': COLORS['text']})
        except Exception as e:
            logger.error(f"Save error: {e}\n{traceback.format_exc()}")
            return html.P(f"❌ Error: {e}", style={'color': COLORS['text']})