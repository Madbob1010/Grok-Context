# dash_app/components/mt5_trading_tab.py
from dash import dcc, html

# Credentials (use uppercase for constants)
LOGIN = 846788
PASSWORD = "Hw7#ApmFfxlJ8P"
SERVER = "Coinexx-demo"

def get_mt5_trading_content(selected_style):
    COLORS = selected_style['COLORS']
    button_style = selected_style['button_style']
    input_style = selected_style['input_style']
    dropdown_style = selected_style['dropdown_style']

    return html.Div([
        html.H3("📈 MT5 Trading Panel", style={'color': COLORS['text']}),
        html.Hr(style={'borderColor': COLORS['border']}),
        html.H4("Connect to MetaTrader 5", style={'color': COLORS['text']}),
        html.Div([
            html.Label("Account Number:", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.Input(
                id='mt5-account-input',
                type='number',
                value=LOGIN,
                style=input_style
            ),
            html.Label("Password:", style={'color': COLORS['text'], 'display': 'block', 'marginTop': '10px'}),
            dcc.Input(
                id='mt5-password-input',
                type='password',
                value=PASSWORD,
                style=input_style
            ),
            html.Label("Server:", style={'color': COLORS['text'], 'display': 'block', 'marginTop': '10px'}),
            dcc.Input(
                id='mt5-server-input',
                type='text',
                value=SERVER,
                style=input_style
            ),
            html.Button('🔗 Connect to MT5', id='mt5-connect-button', n_clicks=0, style={**button_style, 'marginTop': '10px'}),
            dcc.Loading(
                id="loading-mt5-connect",
                type="default",
                children=[
                    html.Div(id='mt5-connect-status', style={'color': COLORS['text'], 'marginTop': '10px'})
                ]
            ),
            dcc.Store(id='mt5-connection-store', data={'connected': False, 'account': None, 'password': None, 'server': None})
        ]),
        html.Hr(style={'borderColor': COLORS['border']}),
        html.H4("Account Information", style={'color': COLORS['text']}),
        html.Div(id='mt5-account-info', style={'color': COLORS['text'], 'margin': '10px 0', 'fontFamily': 'monospace'}),
        html.Hr(style={'borderColor': COLORS['border']}),
        html.H4("Place Trade", style={'color': COLORS['text']}),
        html.Div([
            html.Label("Symbol:", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.Input(
                id='mt5-symbol-input',
                type='text',
                value='EURUSD',  # Changed to match live_runner.py
                style=input_style
            ),
            html.Label("Trade Type:", style={'color': COLORS['text'], 'display': 'block', 'marginTop': '10px'}),
            dcc.Dropdown(
                id='mt5-trade-type',
                options=[
                    {'label': 'Buy', 'value': 'buy'},
                    {'label': 'Sell', 'value': 'sell'}
                ],
                value='buy',
                style=dropdown_style
            ),
            html.Label("Volume (Lots):", style={'color': COLORS['text'], 'display': 'block', 'marginTop': '10px'}),
            dcc.Input(
                id='mt5-volume-input',
                type='number',
                value=0.01,
                min=0.01,
                step=0.01,
                style=input_style
            ),
            html.Button('📊 Place Trade', id='mt5-trade-button', n_clicks=0, style={**button_style, 'marginTop': '10px'}),
            dcc.Loading(
                id="loading-mt5-trade",
                type="default",
                children=[
                    html.Div(id='mt5-trade-status', style={'color': COLORS['text'], 'marginTop': '10px'})
                ]
            )
        ]),
        html.Hr(style={'borderColor': COLORS['border']}),
        html.H4("Close Trade", style={'color': COLORS['text']}),
        html.Div([
            html.Label("Ticket Number:", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.Input(
                id='mt5-close-ticket',
                type='number',
                placeholder='Ticket to Close',
                style=input_style
            ),
            html.Button('❌ Close Trade', id='mt5-close-button', n_clicks=0, style={**button_style, 'marginTop': '10px'}),
            dcc.Loading(
                id="loading-mt5-close",
                type="default",
                children=[
                    html.Div(id='mt5-close-status', style={'color': COLORS['text'], 'marginTop': '10px'})
                ]
            )
        ]),
        html.Hr(style={'borderColor': COLORS['border']}),
        html.H4("Live Trading", style={'color': COLORS['text']}),
        html.Div([
            html.Button('▶ Start Live Trading', id='mt5-start-live-button', n_clicks=0, style={**button_style, 'marginRight': '10px'}),
            html.Button('⏹ Stop Live Trading', id='mt5-stop-live-button', n_clicks=0, style={**button_style}),
            dcc.Loading(
                id="loading-mt5-live",
                type="default",
                children=[
                    html.Div(id='mt5-live-status', style={'color': COLORS['text'], 'marginTop': '10px'})
                ]
            ),
            dcc.Store(id='mt5-live-store', data={'running': False})
        ])
    ], style={
        'backgroundColor': COLORS['background'],
        'padding': '20px',
        'margin': '0',
        'border': COLORS['border'],
        'width': '100%',
        'boxSizing': 'border-box',
        'overflowY': 'auto',
        'scrollbarWidth': 'thin',
        'scrollbarColor': f'{COLORS["accent"]} {COLORS["background"]}'
    })