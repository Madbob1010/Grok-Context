from dash import html, dcc
from pathlib import Path
import vectorbt as vbt
from ..config import INPUT_SHARED_DIR

def get_layout(selected_style=None):
    """Return the layout for the live trading dashboard."""
    file_options = [{'label': f.name, 'value': str(f)} for f in INPUT_SHARED_DIR.glob('*.csv') if f.name != 'signals.csv']
    return html.Div([
        html.H1("Live Trading Dashboard", style={'textAlign': 'center'}),
        dcc.Dropdown(
            id='file-dropdown',
            options=file_options,
            placeholder="Select a file",
            style={'width': '50%', 'margin': 'auto'}
        ),
        dcc.Graph(id='live-price-chart', style={'height': '600px'}),
        html.Div([
            html.Button('Buy', id='buy-button', n_clicks=0, style={'backgroundColor': '#00FF00', 'color': '#000000', 'margin': '10px'}),
            html.Button('Sell', id='sell-button', n_clicks=0, style={'backgroundColor': '#FF0000', 'color': '#FFFFFF', 'margin': '10px'})
        ], style={'textAlign': 'center'}),
        html.Div([
            html.H3("Trade Signals"),
            html.Table([
                html.Tr([html.Th(col) for col in ['Timestamp', 'Signal', 'Price']]),
                html.Tbody(id='signals-table')
            ], style={'width': '100%', 'margin': '10px'}),
        ]),
        html.Div([
            html.H3("Portfolio Metrics"),
            html.Table([
                html.Tr([html.Th(col) for col in ['Metric', 'Value']]),
                html.Tbody(id='portfolio-metrics')
            ], style={'width': '100%', 'margin': '10px'}),
        ]),
        dcc.Interval(id='update-interval', interval=5000, n_intervals=0),
    ], style=selected_style or {'backgroundColor': '#1E1E1E', 'color': '#FFFFFF'})

def moving_average_crossover(data, fast_window=10, slow_window=30):
    """Generate signals using moving average crossover strategy."""
    fast_ma = data['close'].rolling(window=fast_window).mean()
    slow_ma = data['close'].rolling(window=slow_window).mean()
    entries = (fast_ma > slow_ma) & (fast_ma.shift(1) <= slow_ma.shift(1))
    exits = (fast_ma < slow_ma) & (fast_ma.shift(1) >= slow_ma.shift(1))
    return entries, exits