from dash import dcc, html
import datetime
import os
from trading_bot.config import settings

def get_data_load_content(selected_style):
    COLORS = selected_style['COLORS']
    button_style = selected_style['button_style']
    dropdown_style = selected_style['dropdown_style']
    input_style = selected_style['input_style']
    date_picker_range_style = selected_style['date_picker_range_style']

    return html.Div([
        html.H3("📡 Fetch Cryptocurrency Data", style={'color': COLORS['text']}),

        html.Div([
            html.Label("Symbol (e.g., BTCUSDT):", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.Input(
                id='symbol-input',
                value='BTCUSDT',
                type='text',
                style=input_style
            )
        ]),

        html.Div([
            html.Label("Date Range:", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.DatePickerRange(
                id='fetch-date-range',
                start_date=(datetime.datetime.now() - datetime.timedelta(days=7)).strftime('%Y-%m-%d'),
                end_date=datetime.datetime.now().strftime('%Y-%m-%d'),
                display_format='YYYY-MM-DD',
                style=date_picker_range_style
            )
        ]),

        html.Button('🔄 Fetch Data', id='fetch-button', n_clicks=0, style={**button_style, 'marginBottom': '12px'}),
        dcc.Loading(
            id="loading-fetch",
            type="default",
            children=[
                html.Div(id='fetch-status', style={'color': COLORS['text'], 'marginTop': '10px'})
            ]
        ),

        html.Hr(style={'borderColor': COLORS['border']}),

        html.H3("🛠 Reprocess CSV Data", style={'color': COLORS['text']}),

        html.Div([
            html.Label("Select CSV File:", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.Dropdown(
                id='reprocess-csv-dropdown',
                options=[{'label': s, 'value': s} for s in os.listdir(settings.DATA_DIR) if s.endswith('.csv')],
                value=None,
                style=dropdown_style
            )
        ]),

        html.Div([
            html.Label("Date Range:", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.DatePickerRange(
                id='reprocess-date-range',
                display_format='YYYY-MM-DD',
                end_date=datetime.datetime.now().strftime('%Y-%m-%d'),
                max_date_allowed=datetime.datetime.now(),
                style=date_picker_range_style
            )
        ]),

        html.Div([
            html.Label("Target Timeframe:", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.Dropdown(
                id='reprocess-timeframe',
                options=[
                    {'label': '1 Minute', 'value': '1min'},
                    {'label': '5 Minutes', 'value': '5min'},
                    {'label': '15 Minutes', 'value': '15min'},
                    {'label': '1 Hour', 'value': '1H'},
                ],
                value='1min',
                style=dropdown_style
            )
        ]),

        html.Button('⚙️ Reprocess Data', id='reprocess-button', n_clicks=0, style={**button_style, 'marginTop': '6px'}),
        dcc.Loading(
            id="loading-reprocess",
            type="default",
            children=[
                html.Div(id='reprocess-status', style={'color': COLORS['text'], 'marginTop': '10px'})
            ]
        )
    ], style={
        'backgroundColor': COLORS['background'],
        'padding': '20px',
        'margin': '0',  # Remove default margins
        'border': COLORS['border'],
        'width': '100%',  # Ensure full width
        'boxSizing': 'border-box',  # Include padding/border in width
        'overflowY': 'auto',  # Enable scrolling if content overflows
        'scrollbarWidth': 'thin',  # Thin scrollbar
        'scrollbarColor': f'{COLORS["accent"]} {COLORS["background"]}'  # Themed scrollbar
    })