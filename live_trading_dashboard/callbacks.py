from dash.dependencies import Input, Output, State
import pandas as pd
import vectorbt as vbt
import plotly.graph_objs as go
from dash import html
from pathlib import Path
from .config import SIGNALS_DIR
from .data_handler import df, update_file

def register_callbacks(app):
    """Register callbacks for the live trading dashboard."""
    @app.callback(
        Output('file-dropdown', 'options'),
        Input('update-interval', 'n_intervals')
    )
    def update_dropdown_options(n):
        from pathlib import Path
        from .config import INPUT_SHARED_DIR
        files = [f for f in INPUT_SHARED_DIR.glob('*.csv') if f.name != 'signals.csv']
        print(f"Files found: {files}")  # Debug
        return [{'label': f.name, 'value': str(f)} for f in files]

    @app.callback(
        Output('live-price-chart', 'figure'),
        [Input('update-interval', 'n_intervals'), Input('file-dropdown', 'value')]
    )
    def update_price_chart(n, file_path):
        global df
        if not file_path:
            print("No file selected")  # Debug
            return go.Figure()
        df = update_file(file_path)
        if df.empty:
            print(f"No data loaded for {file_path}")  # Debug
            return go.Figure()
        print(f"Plotting data: {len(df)} rows, columns: {df.columns.tolist()}")  # Debug
        fig = go.Figure(data=[
            go.Candlestick(
                x=df.index,
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name='OHLC'
            )
        ])
        fig.update_layout(
            title=f"Live Chart ({Path(file_path).name})",
            xaxis_title="Time",
            yaxis_title="Price",
            template='plotly_dark',
            xaxis_rangeslider_visible=False
        )
        return fig

    @app.callback(
        Output('signals-table', 'children'),
        [Input('update-interval', 'n_intervals'), Input('buy-button', 'n_clicks'), Input('sell-button', 'n_clicks')],
        State('file-dropdown', 'value')
    )
    def update_signals_table(n, buy_clicks, sell_clicks, file_path):
        from dash import callback_context
        ctx = callback_context
        signals_df = pd.DataFrame()
        for signal_file in SIGNALS_DIR.glob('*.csv'):
            try:
                temp_df = pd.read_csv(signal_file)
                signals_df = pd.concat([signals_df, temp_df], ignore_index=True) if not signals_df.empty else temp_df
            except Exception as e:
                print(f"Error reading signal file {signal_file}: {e}")
        if ctx.triggered and ctx.triggered[0]['prop_id'] in ['buy-button.n_clicks', 'sell-button.n_clicks'] and file_path:
            signal_type = 'buy' if ctx.triggered[0]['prop_id'] == 'buy-button.n_clicks' else 'sell'
            global df
            df = update_file(file_path)
            if not df.empty:
                new_signal = pd.DataFrame({
                    'timestamp': [pd.Timestamp.now()],
                    'signal': [signal_type],
                    'price': [df['close'].iloc[-1]]
                })
                signal_file = SIGNALS_DIR / f"trade_signals_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv"
                new_signal.to_csv(signal_file, mode='a', header=not signal_file.exists(), index=False)
                signals_df = pd.concat([signals_df, new_signal], ignore_index=True) if not signals_df.empty else new_signal
        if signals_df.empty:
            return []
        rows = []
        for _, row in signals_df.tail(5).iterrows():
            rows.append(html.Tr([
                html.Td(row['timestamp']),
                html.Td(row['signal']),
                html.Td(row['price'])
            ]))
        return rows

    @app.callback(
        Output('portfolio-metrics', 'children'),
        Input('update-interval', 'n_intervals')
    )
    def update_portfolio_metrics(n):
        signals_df = pd.DataFrame()
        for signal_file in SIGNALS_DIR.glob('*.csv'):
            try:
                temp_df = pd.read_csv(signal_file)
                signals_df = pd.concat([signals_df, temp_df], ignore_index=True) if not signals_df.empty else temp_df
            except Exception as e:
                print(f"Error reading signal file {signal_file}: {e}")
        if signals_df.empty or df.empty:
            return []
        signals_df['timestamp'] = pd.to_datetime(signals_df['timestamp'])
        entries = signals_df['signal'] == 'buy'
        exits = signals_df['signal'] == 'sell'
        prices = df['close'].reindex(signals_df['timestamp'], method='ffill')
        pf = vbt.Portfolio.from_signals(
            close=prices,
            entries=entries,
            exits=exits,
            size=1.0,
            freq='15min'
        )
        metrics = [
            ('Total Return', f"{pf.total_return():.2%}"),
            ('Sharpe Ratio', f"{pf.sharpe_ratio():.2f}"),
            ('Max Drawdown', f"{pf.max_drawdown():.2%}"),
            ('Win Rate', f"{pf.win_rate():.2%}")
        ]
        return [html.Tr([html.Td(metric), html.Td(value)]) for metric, value in metrics]