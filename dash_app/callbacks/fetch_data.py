from dash import Input, Output, State
import datetime
from trading_bot.datalinux2 import fetch_multiple_cryptos
from dash_app.config.settings import DATA_DIR
import logging
import os

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def register_callback(app):
    """Register the fetch_data callback for the Dash app."""
    @app.callback(
        Output('fetch-status', 'children'),
        Input('fetch-button', 'n_clicks'),
        State('symbol-input', 'value'),
        State('fetch-date-range', 'start_date'),  # Updated ID
        State('fetch-date-range', 'end_date')     # Updated ID
    )
    def fetch_data(n_clicks, symbols_input, start_date, end_date):
        if n_clicks is None or n_clicks == 0:
            return "Enter details and click 'Fetch Data' to start."

        if not symbols_input or not isinstance(symbols_input, str):
            logging.error("Invalid or empty symbol input provided")
            return "Error: Please provide valid symbols (e.g., BTCUSDT or BTCUSDT,ETHUSDT)."

        symbols = [s.strip().upper() for s in symbols_input.split(',') if s.strip()]
        if not symbols:
            logging.error("No valid symbols provided after parsing")
            return "Error: No valid symbols provided."

        if not start_date or not end_date:
            logging.error("Missing start or end date")
            return "Error: Please select both start and end dates."

        logging.debug(f"Fetching data for {symbols}, {start_date}, {end_date}")
        try:
            start_date = datetime.datetime.strptime(start_date, '%Y-%m-%d')
            end_date = datetime.datetime.strptime(end_date, '%Y-%m-%d')

            if start_date >= end_date:
                logging.error("Start date is not before end date")
                return "Error: Start date must be before end date."

            data_dir = str(os.path.expanduser(DATA_DIR))
            os.makedirs(data_dir, exist_ok=True)

            csv_paths = fetch_multiple_cryptos(symbols, start_date, end_date, data_dir)

            if csv_paths:
                logging.info(f"Data saved to {csv_paths}")
                return f"Success: Data for {', '.join(symbols)} saved to {', '.join(csv_paths)}"
            else:
                logging.error(f"No data fetched for {symbols}")
                return f"Error: No data fetched for {', '.join(symbols)}."
        except ValueError as e:
            logging.error(f"Date parsing error: {str(e)}")
            return f"Error: Invalid date format. Use YYYY-MM-DD."
        except Exception as e:
            logging.error(f"Fetch error: {str(e)}")
            return f"Error: {str(e)}"