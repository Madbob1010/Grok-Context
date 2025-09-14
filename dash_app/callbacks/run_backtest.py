from dash import Input, Output, State, html, dash
import pandas as pd
import os
import json
import plotly.graph_objects as go
from pathlib import Path
from dash_app.config.settings import DATA_DIR, PLOTS_DIR, PLOT_TEMPLATE, PLOT_HEIGHT, PLOT_WIDTH, RESULTS_DIR
from trading_bot.backtest.backtester.load_config import load_config
from trading_bot.backtest.backtester.run_vectorbt_backtest import run_vectorbt_backtest
from trading_bot.backtest.backtester.styled_formatter import StyledFormatter
from trading_bot.backtest.backtester.setup_logging import setup_logging 
from dash_app.config.paths import CONFIG_DIR
import logging
import traceback
import time

def save_result(symbol, best_combo, best_return, use_lstm, plot_filepath):
    """Save backtest results to a JSON file in RESULTS_DIR with directory creation and enhanced error handling."""
    result_data = {
        "symbol": symbol,
        "best_parameters": {
            indicator: {k: v for k, v in params} for indicator, params in best_combo
        },
        "best_return": best_return * 100,  # Convert to percentage
        "use_lstm": use_lstm,
        "plot_filepath": str(plot_filepath) if plot_filepath else None
    }
    result_dir = Path(RESULTS_DIR)
    result_dir.mkdir(parents=True, exist_ok=True)  # Create directory if it doesn't exist
    result_file = result_dir / f"{symbol}_backtest_result.json"
    try:
        with open(result_file, "w") as f:
            json.dump(result_data, f, indent=4)
    except Exception as e:
        logging.error(f"Failed to save results for {symbol} to {result_file}: {e} - Data: {result_data}")
        raise

def register_callback(app):
    formatter = StyledFormatter('%(message)s')
    logger = logging.getLogger()
    logger.handlers.clear()
    logger.setLevel(logging.INFO)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)
    """Register the run_backtest callback with a dynamic config dropdown."""
    @app.callback(
        Output('backtest-status', 'children'),
        Output('price-chart', 'figure', allow_duplicate=True),
        Output('config-dropdown', 'options'),  # Dynamically update dropdown options
        Input('backtest-button', 'n_clicks'),
        State('config-dropdown', 'value'),    # Use State to avoid triggering on dropdown change
        State('backtest-csv-dropdown', 'value'),
        State('backtest-options', 'value'),
        State('optimization-checklist', 'value'),
        prevent_initial_call=True
    )
    def run_backtest_callback(n_clicks, selected_config, csv_files, options, selected_opts):
        """
        Execute backtest for selected CSV files with a dynamically loaded config file and display results and plot.
        Only runs when backtest-button is clicked.
        """
        logging.info("Backtest triggered")

        default_result = (
            html.P("Select a config file and click 'Run Backtest' to start.", style={'color': 'orange'}),
            go.Figure().update_layout(
                title="No plot generated",
                template=PLOT_TEMPLATE,
                height=PLOT_HEIGHT,
                width=PLOT_WIDTH
            ),
            []  # Default empty options for dropdown
        )

        try:
            # Populate config dropdown options
            config_dir = Path(os.getenv("CONFIG_DIR", CONFIG_DIR))
            config_files = [f for f in os.listdir(config_dir) if f.endswith('.json')]
            config_options = [{'label': f.replace('.json', ''), 'value': f.replace('.json', '')} for f in config_files]
            if not config_options:
                logging.error(f"No config files found in {config_dir}")
                return html.P(f"No config files found in {config_dir}", style={'color': 'red'}), default_result[1], config_options

            # Set default config to 'config.json' if available
            if selected_config is None:
                default_config = 'config' if 'config.json' in config_files else config_files[0].replace('.json', '') if config_files else None
                selected_config = default_config
                logging.info("Config loaded")

            # Only proceed with backtest if button is clicked
            if n_clicks is None:
                return default_result[0], default_result[1], config_options

            if not csv_files:
                logging.error("No CSV files selected")
                return html.P("Error: Please select at least one CSV file or 'All Files'.", style={'color': 'red'}), default_result[1], config_options

            # Validate and clean selected_config
            selected_config = selected_config.replace('.json', '') if selected_config else None
            if not selected_config or selected_config not in [opt['value'] for opt in config_options]:
                logging.error(f"Invalid config selected: {selected_config}")
                return html.P("Please select a valid config file.", style={'color': 'red'}), default_result[1], config_options

            use_lstm = 'use_lstm' in (options or [])
            plot_enabled = 'plot' in (options or [])
            logging.info("Options parsed")

            config_path = config_dir / f"{selected_config}.json"
            if not config_path.exists():
                logging.error(f"Config file not found at {config_path}")
                raise FileNotFoundError(f"Config file not found at {config_path}")
            config = load_config(config_path)
            logging.info("Config loaded")

            config["enabled_optimizations"]     = selected_opts or []

            config["use_trailing_exit"]         = "sl_tp" in selected_opts
            config["use_volume_surge"]          = "volume_surge" in selected_opts
            config["drawdown_guard"]            = "drawdown_guard" in selected_opts
            config["use_regime_filter"]         = "regime_detection" in selected_opts
            config["use_mtf_confirm"]           = "mtf_confirm" in selected_opts
            config["use_hour_mask"]             = "hour_mask" in selected_opts
            config["use_crash_protection"]      = "crash_protection" in selected_opts
            config["adaptive_smoothing"]        = "adaptive_smoothing" in selected_opts
            config["use_signal_stacking"]       = "signal_stacking" in selected_opts

            # Handle 'all' CSV selection
            if csv_files == ['all']:
                csv_files = [f for f in os.listdir(DATA_DIR) if f.endswith('.csv')]
            else:
                csv_files = [f for f in csv_files]

            results = []
            latest_fig = go.Figure().update_layout(
                title="No valid plot generated",
                template=PLOT_TEMPLATE,
                height=PLOT_HEIGHT,
                width=PLOT_WIDTH
            )

            for csv_file in csv_files:
                csv_path = os.path.join(DATA_DIR, csv_file)
                symbol = csv_file.split('_')[0]
                logging.info("Running backtest")
                results.append(f"Running backtest on {symbol}...")

                try:
                    df = pd.read_csv(csv_path)
                    if 'timestamp' not in df.columns or 'close' not in df.columns:
                        logging.error(f"Invalid CSV {csv_file}: missing required columns")
                        results.append(f"{symbol}: Invalid CSV")
                        continue

                    df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
                    df.set_index('timestamp', inplace=True)
                    if df.index.isna().all():
                        logging.error(f"Invalid timestamps in {csv_file}")
                        results.append(f"{symbol}: Invalid timestamps")
                        continue

                    min_rows = 75 if use_lstm else 60
                    if df['close'].isna().any() or len(df) < min_rows:
                        logging.error(f"Error: Insufficient rows or NaN values in {csv_file}, rows={len(df)}, required={min_rows}")
                        results.append(f"{symbol}: Invalid data")
                        continue

                    logging.info("Processing symbol")

                    start_time = time.time()
                    result = run_vectorbt_backtest(
                        df=df,
                        symbol=symbol,
                        config=config,
                        use_lstm=use_lstm,
                        plot=True,  # Force plot generation
                        config_path=config_path
                    )
                    elapsed_time = time.time() - start_time
                    logging.info("Backtest complete")

                    if result is None or len(result) != 8:
                        logging.error(f"Backtest returned invalid result for {symbol}: {result}")
                        results.append(f"{symbol}: Backtest failed")
                        continue

                    portfolios, best_combo, best_return, entries, exits, lstm_predictions, plot_filepath, plot_fig = result

                    if best_combo:
                        result_text = f"Backtest finished {symbol}: Best Parameters: "
                        for indicator, params in best_combo:
                            param_dict = dict(params)
                            param_str = ', '.join(f"{k}={v}" for k, v in param_dict.items())
                            result_text += f"{indicator} ({param_str}), "
                        result_text += f"Return: {best_return*100:.2f}%"
                        results.append(result_text)

                        try:
                            save_result(symbol, best_combo, best_return, use_lstm, plot_filepath)
                        except Exception as e:
                            logging.error(f"Failed to save results for {symbol}: {e}")
                            results.append(f"{symbol}: Error saving results: {e}")

                        if plot_fig is not None:
                            latest_fig = plot_fig
                            
                        elif plot_filepath and os.path.exists(plot_filepath):
                            latest_fig = go.Figure().update_layout(
                                title=f"Backtest plot saved for {symbol}",
                                annotations=[
                                    dict(
                                        text=f"View plot at {plot_filepath}",
                                        x=0.5,
                                        y=0.5,
                                        showarrow=False,
                                        font=dict(size=16),
                                        xref="paper",
                                        yref="paper"
                                    )
                                ],
                                template=PLOT_TEMPLATE,
                                height=PLOT_HEIGHT,
                                width=PLOT_WIDTH
                            )
                            
                        else:
                            latest_fig = go.Figure().update_layout(
                                title="Plotting not generated",
                                template=PLOT_TEMPLATE,
                                height=PLOT_HEIGHT,
                                width=PLOT_WIDTH
                            )
                            
                except Exception as e:
                    logging.info(f"Exception occurred: {e}")
                    results.append(f"{symbol}: Exception occurred: {e}")
                    continue

            if results:
                result_html = html.Ul([html.Li(result, style={'color': 'white' if 'Error' not in result else 'red', 'fontSize': 16}) for result in results])
                
            else:
                result_html = html.P("No valid results generated.", style={'color': 'red', 'fontSize': 16})
                logging.info("No results found")
                

            return result_html, latest_fig, config_options

        except Exception as e:
            logging.error(f"Unexpected error in callback: {e}\n{traceback.format_exc()}")
            return default_result