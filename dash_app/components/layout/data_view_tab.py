from dash import dcc, html, callback, Output, Input
import os
import json
from typing import List, Dict
import logging
from trading_bot.config import settings
from pathlib import Path
from ...config.paths import CONFIG_DIR 

# Set up logging for troubleshooting
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_data_view_content(selected_style):
    COLORS = selected_style['COLORS']
    button_style = selected_style['button_style']
    dropdown_style = selected_style['dropdown_style']
    input_style = selected_style['input_style']

    config_dir = Path(os.getenv("CONFIG_DIR", CONFIG_DIR))
    data_dir = Path(settings.DATA_DIR)

    # Log directory paths for troubleshooting
    logger.info(f"Config directory: {config_dir}")
    logger.info(f"Data directory: {data_dir}")

    config_files = [f for f in os.listdir(config_dir) if f.endswith('.json')] if config_dir.exists() and config_dir.is_dir() else []
    default_config = 'config' if 'config.json' in config_files else config_files[0] if config_files else None
    logger.info(f"Config files found: {config_files}")

    csv_options: List[Dict[str, str]] = (
        [{'label': 'Entire File', 'value': 'all'}] +
        [{'label': s, 'value': s} for s in os.listdir(data_dir) if s.endswith('.csv')]
    ) if data_dir.exists() and data_dir.is_dir() else [{'label': 'Entire File', 'value': 'all'}]
    logger.info(f"CSV options: {csv_options}")

    return html.Div([
        dcc.Store(id='theme-store', data=COLORS),

        html.H3("View Cryptocurrency Data", style={'color': COLORS['text']}),

        html.Label("Select Cryptocurrency Data:", style={'color': COLORS['text']}),
        dcc.Dropdown(
            id='symbol-dropdown',
            options=[{'label': s, 'value': s} for s in os.listdir(data_dir) if s.endswith('.csv')] if data_dir.exists() and data_dir.is_dir() else [],
            value=None,
            style=dropdown_style
        ),

        dcc.Loading(
            id="loading-backtest",
            type="default",
            children=[
                dcc.Graph(id='price-chart', style={
                    'border': COLORS['border'],
                    'backgroundColor': COLORS['accent'],
                    'width': '100%',
                    'boxSizing': 'border-box'
                }),
                html.Div(id='backtest-status', style={'color': COLORS['text'], 'margin': '10px 0'})
            ]
        ),

        html.Hr(style={'borderColor': COLORS['border']}),

        html.H3("Configuration", style={'color': COLORS['text']}),
        html.Label("Select Config File:", style={'color': COLORS['text']}),
        dcc.Dropdown(
            id='config-dropdown',
            options=[{'label': f.replace('.json', ''), 'value': f.replace('.json', '')} for f in config_files],
            value=default_config,
            placeholder="Select a config file",
            style=dropdown_style
        ),

        html.Div(
            id='config-editor',
            style={
                'margin': '20px 0',
                'padding': '10px',
                'border': COLORS['border'],
                'backgroundColor': COLORS['accent'],
                'color': COLORS['text'],
                'fontFamily': 'monospace',
                'minHeight': '300px',
                'overflowY': 'auto'
            }
        ),

        html.Div([
            html.P("Enter a config name and click 💾 Save Config!", style={
                'color': COLORS['text'],
                'fontWeight': 'bold',
                'marginBottom': '6px'
            }),
            dcc.Input(
                id='config-save-name',
                type='text',
                placeholder='Config name',
                style=input_style
            ),
            html.Button('💾 Save Config', id='save-config-button', n_clicks=0, style={**button_style, 'marginLeft': '10px'})
        ]),

        html.Div(id='save-config-status', style={'color': COLORS['text'], 'margin': '10px 0'}),

        html.Hr(style={'borderColor': COLORS['border']}),

        html.H3("Optimization Filters", style={'color': COLORS['text'], 'marginBottom': '10px'}),

        html.Div([
            html.Div([
                dcc.Checklist(
                    id='optimization-checklist',
                    options=[
                        {'label': '#1 Dynamic SL/TP', 'value': 'sl_tp'},
                        {'label': '#2 Volume Surge Filter', 'value': 'volume_surge'},
                        {'label': '#3 Drawdown Guard', 'value': 'drawdown_guard'},
                        {'label': '#4 Regime Detection', 'value': 'regime_detection'},
                        {'label': '#5 Multi-Timeframe Confirmation', 'value': 'mtf_confirm'},
                        {'label': '#6 Time-of-Day Bias', 'value': 'hour_mask'},
                        {'label': '#7 Crash Protection', 'value': 'crash_protection'},
                        {'label': '#8 Adaptive Smoothing', 'value': 'adaptive_smoothing'},
                        {'label': '#9 Signal Stacking', 'value': 'signal_stacking'}
                    ],
                    value=[
                        'sl_tp', 'volume_surge', 'drawdown_guard', 'regime_detection',
                        'mtf_confirm', 'hour_mask', 'crash_protection',
                        'adaptive_smoothing', 'signal_stacking'
                    ],
                    style={'color': COLORS['text'], 'marginBottom': '10px'},
                    labelStyle={'display': 'block', 'marginBottom': '6px'}
                )
            ], style={'width': '45%', 'display': 'inline-block'}),

            html.Div([
                html.P("Optimization Legend", style={'color': COLORS['text'], 'fontWeight': 'bold', 'marginBottom': '6px'}),
                html.Ul([
                    html.Li("✅ Recommended", style={'color': COLORS['text'], 'fontSize': '13px'}),
                    html.Li("☑️ Sometimes helpful", style={'color': COLORS['text'], 'fontSize': '13px'}),
                    html.Li("❌ Not typically useful", style={'color': COLORS['text'], 'fontSize': '13px'})
                ])
            ], style={'width': '50%', 'display': 'inline-block', 'verticalAlign': 'top', 'paddingLeft': '20px'})
        ]),

        html.Hr(style={'borderColor': COLORS['border']}),

        html.H3("Indicator Optimization Matrix", style={'color': COLORS['text'], 'marginBottom': '10px'}),

        html.Div(id='optimization-recommendation-table', style={'marginBottom': '30px'}),
        html.H3("Run Backtest", style={'color': COLORS['text']}),

        html.Label("Select CSV Files (or Entire File):", style={'color': COLORS['text']}),
        dcc.Dropdown(
            id='backtest-csv-dropdown',
            options=csv_options, # type: ignore
            value=None,
            multi=True,
            style=dropdown_style
        ),

        html.Label("Backtest Options:", style={'color': COLORS['text']}),
        dcc.Checklist(
            id='backtest-options',
            options=[
                {'label': 'Generate Plot', 'value': 'plot'},
                {'label': 'Use LSTM', 'value': 'use_lstm'}
            ],
            value=['plot'],
            style={'color': COLORS['text'], 'margin': '10px'}
        ),

        html.Button('🚀 Run Backtest', id='backtest-button', n_clicks=0, style={**button_style, 'marginTop': '10px'})
    ], style={
        'backgroundColor': COLORS['background'],
        'padding': '20px',
        'margin': '0',
        'border': COLORS['border'],
        'width': '100%',
        'boxSizing': 'border-box',
        'overflowY': 'auto'
    })

# === Scoring Logic ===
def generate_optimization_scores(indicator_names: List[str], COLORS: Dict[str, str]) -> html.Table:
    optimization_keys = [
        "sl_tp", "volume_surge", "drawdown_guard", "regime_detection",
        "mtf_confirm", "hour_mask", "crash_protection",
        "adaptive_smoothing", "signal_stacking"
    ]

    def score(indicator: str, opt: str) -> str:
        if indicator in ["ADX", "Supertrend", "MomentumSlope"]:
            return "✅ Recommended" if opt in ["regime_detection", "crash_protection"] else \
                   "☑️ Sometimes helpful" if opt == "signal_stacking" else "❌ Not typically useful"
        elif indicator in ["RSI", "MACD", "CCI", "MOM", "STOCH", "STOCHRSI", "TRIX", "TSF"]:
            return "✅ Recommended" if opt in ["adaptive_smoothing", "signal_stacking"] else \
                   "☑️ Sometimes helpful" if opt in ["volume_surge", "mtf_confirm"] else "❌ Not typically useful"
        elif indicator in ["OBV", "ADOSC", "BOP", "AD", "MFI"]:
            return "✅ Recommended" if opt == "volume_surge" else \
                   "☑️ Sometimes helpful" if opt == "signal_stacking" else "❌ Not typically useful"
        elif indicator in ["SAR", "ATR", "ATRPercent", "TRANGE"]:
            return "✅ Recommended" if opt == "sl_tp" else "☑️ Sometimes helpful"
        elif indicator in ["VAR", "STDDEV", "ROC_Threshold", "NATR"]:
            return "✅ Recommended" if opt == "drawdown_guard" else "☑️ Sometimes helpful"
        return "☑️ Sometimes helpful"

    header = html.Tr([
        html.Th("Indicator", style={
            'textAlign': 'left',
            'padding': '8px',
            'border': COLORS['border'],
            'backgroundColor': COLORS['accent'],
            'color': COLORS['text'],
            'fontWeight': 'bold'
        }),
        *[html.Th(f"#{i+1} {opt.replace('_',' ').title()}", style={
            'textAlign': 'center',
            'padding': '8px',
            'border': COLORS['border'],
            'backgroundColor': COLORS['accent'],
            'color': COLORS['text'],
            'fontWeight': 'bold'
        }) for i, opt in enumerate(optimization_keys)]
    ])

    rows = []
    for name in sorted(set(indicator_names)):
        row = [html.Td(name, style={
            'textAlign': 'left',
            'padding': '8px',
            'border': COLORS['border'],
            'color': COLORS['text']
        })]
        for opt in optimization_keys:
            label = score(name, opt)
            row.append(html.Td(label, style={
                'textAlign': 'center',
                'padding': '8px',
                'border': COLORS['border'],
                'color': COLORS['text'],
                'fontSize': '13px'
            }))
        rows.append(html.Tr(row))

    return html.Table([header] + rows, style={
        'width': '100%',
        'borderCollapse': 'collapse',
        'marginTop': '10px',
        'backgroundColor': COLORS['background']
    })

# === Callback (Registered properly at top level) ===
@callback(
    Output('optimization-recommendation-table', 'children'),
    Input('config-dropdown', 'value'),
    Input('theme-store', 'data')
)
def update_recommendation_table(config_name: str, COLORS: Dict[str, str]):
    if not config_name:
        return html.Div("No config selected", style={'color': 'gray', 'fontStyle': 'italic'})

    config_path = os.path.join(CONFIG_DIR, f"{config_name}.json")
    try:
        with open(config_path, 'r') as f:
            config_data = json.load(f)
            entry = config_data.get("entry_indicators", [])
            exit = config_data.get("exit_indicators", [])
            names = [i["name"] for i in entry + exit if "name" in i]
    except Exception as e:
        logger.error(f"Error loading config: {str(e)}")
        return html.Div(f"Error loading config: {str(e)}", style={'color': 'red'})

    return generate_optimization_scores(names, COLORS)