import pandas as pd
import plotly.graph_objects as go
import logging

from typing import Dict, List

def create_dynamic_plot(df: pd.DataFrame, entries: pd.Series, exits: pd.Series, indicators: Dict, symbol: str, plot_config: Dict, best_combo: list, indicators_dict: Dict) -> go.Figure:
    """Create a dynamic Plotly figure with price and all indicators overlaid on the same plot."""
    try:
        fig = go.Figure()

        # Add price trace
        fig.add_trace(
            go.Scatter(x=df.index, y=df['close'], mode='lines', name='Close Price', line=dict(color='blue'))
        )

        # Collect all indicator series to plot
        plot_series = []
        for name, params_tuple in best_combo:
            indicator = indicators_dict.get(name)
            if not indicator or 'plot' not in indicator:
                continue
            params = dict(params_tuple)
            param_str = '_'.join(f"{k}_{str(v).replace('.', '_')}" for k, v in params.items())
            if isinstance(indicator['plot'], bool) and indicator['plot']:
                series_name = f"{name}_{param_str}"
                if series_name in indicators and len(indicators[series_name]) == len(df):
                    plot_series.append(series_name)
            elif isinstance(indicator['plot'], list):
                for output_name in indicator['plot']:
                    series_name = f"{name}_{output_name}_{param_str}"
                    if series_name in indicators and len(indicators[series_name]) == len(df):
                        plot_series.append(series_name)

        # Add indicator traces
        colors = ['red', 'green', 'purple', 'orange']  # Cycle through colors for indicators
        for i, series_name in enumerate(plot_series):
            color = colors[i % len(colors)]
            fig.add_trace(
                go.Scatter(x=df.index, y=indicators[series_name], mode='lines', name=series_name, line=dict(color=color, dash='dash' if 'MACD' in series_name else 'solid'))
            )
            if "RSI" in series_name:
                fig.add_hline(y=30, line_dash="dash", line_color="gray", annotation_text="Oversold", annotation_position="top right")
                fig.add_hline(y=70, line_dash="dash", line_color="gray", annotation_text="Overbought", annotation_position="top left")

        # Add buy/sell signals
        buy_index = entries[entries].index.intersection(df.index)
        fig.add_trace(
            go.Scatter(
                x=buy_index,
                y=df.loc[buy_index, 'close'],
                mode='markers',
                name='Buy Signal',
                marker=dict(symbol='triangle-up', color='green', size=10)
            )
        )

        sell_index = exits[exits].index.intersection(df.index)
        fig.add_trace(
            go.Scatter(
                x=sell_index,
                y=df.loc[sell_index, 'close'],
                mode='markers',
                name='Sell Signal',
                marker=dict(symbol='triangle-down', color='red', size=10)
            )
        )

        # Update layout
        fig.update_layout(
            title=f'Backtest Results for {symbol} with All Indicators',
            template=plot_config.get('template', 'plotly'),
            showlegend=True,
            xaxis_title="Date",
            yaxis_title="Price / Indicator Value",
            height=plot_config.get('height', 800),
            width=plot_config.get('width', 1200),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )

        # Optionally add a secondary y-axis if scales differ significantly (e.g., for RSI)
        # This is commented out but can be enabled if needed
        # fig.update_layout(
        #     yaxis2=dict(title="Indicator Value", overlaying='y', side='right'),
        # )
        # for series_name in plot_series:
        #     if "RSI" in series_name or "MACD" in series_name:
        #         fig.update_traces(yaxis="y2", selector=dict(name=series_name))

        fig.update_xaxes(matches='x')
        return fig
    except Exception as e:
        logging.error(f"Plot creation failed: {e}")
        raise
