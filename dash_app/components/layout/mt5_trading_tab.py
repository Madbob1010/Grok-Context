from dash import dcc, html, callback, Output, Input

def get_mt5_trading_content(selected_style):
    COLORS = selected_style['COLORS']
    button_style = selected_style['button_style']
    input_style = selected_style['input_style']
    dropdown_style = selected_style['dropdown_style']

    return html.Div([
        html.H3("📈 MT5 Trading (Blueprint)", style={'color': COLORS['text']}),
        html.Hr(style={'borderColor': COLORS['border']}),
        html.H4("Connect to MetaTrader 5", style={'color': COLORS['text']}),
        html.Div([
            html.Label("Account Number:", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.Input(
                id='mt5-account-input',
                type='number',
                placeholder='MT5 Account Number',
                style=input_style
            ),
            html.Label("Password:", style={'color': COLORS['text'], 'display': 'block', 'marginTop': '10px'}),
            dcc.Input(
                id='mt5-password-input',
                type='password',
                placeholder='MT5 Password',
                style=input_style
            ),
            html.Label("Server:", style={'color': COLORS['text'], 'display': 'block', 'marginTop': '10px'}),
            dcc.Input(
                id='mt5-server-input',
                type='text',
                placeholder='MT5 Server',
                style=input_style
            ),
            html.Button('🔗 Connect to MT5', id='mt5-connect-button', n_clicks=0, style={**button_style, 'marginTop': '10px'}),
            dcc.Loading(
                id="loading-mt5-connect",
                type="default",
                children=[
                    html.Div(id='mt5-connect-status', style={'color': COLORS['text'], 'marginTop': '10px'})
                ]
            )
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
                value='BTCUSD',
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

# === Callback for MT5 Connection (Dummy Blueprint) ===
@callback(
    Output('mt5-connect-status', 'children'),
    Output('mt5-account-info', 'children'),
    Input('mt5-connect-button', 'n_clicks'),
    Input('mt5-account-input', 'value'),
    Input('mt5-password-input', 'value'),
    Input('mt5-server-input', 'value')
)
def connect_to_mt5(n_clicks, account, password, server):
    if n_clicks == 0 or not account or not password or not server:
        return "Enter account details to connect.", ""
    # Dummy response for blueprint visuals
    info_text = (
        f"Account: {account}\n"
        f"Balance: 10000.00\n"
        f"Equity: 10000.00\n"
        f"Margin: 0.00\n"
        f"Free Margin: 10000.00"
    )
    return "Connected to MT5 successfully! (Dummy)", info_text

# === Callback for Placing Trade (Dummy Blueprint) ===
@callback(
    Output('mt5-trade-status', 'children'),
    Input('mt5-trade-button', 'n_clicks'),
    Input('mt5-symbol-input', 'value'),
    Input('mt5-trade-type', 'value'),
    Input('mt5-volume-input', 'value')
)
def place_trade(n_clicks, symbol, trade_type, volume):
    if n_clicks == 0 or not symbol or not trade_type or not volume:
        return "Enter trade details to proceed."
    # Dummy response for blueprint visuals
    return f"Trade placed successfully! (Dummy) Order: 123456789 Symbol: {symbol} Type: {trade_type} Volume: {volume}"