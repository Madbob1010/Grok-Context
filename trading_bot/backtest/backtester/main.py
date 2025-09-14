import pandas as pd
import os

from trading_bot.backtest.backtester.load_config import load_config
from trading_bot.backtest.backtester.run_vectorbt_backtest import run_vectorbt_backtest
from dash_app.config.paths import CONFIG_DIR, DATA_DIR

def main(df: pd.DataFrame, symbol: str, config_path: str, use_lstm: bool = False, plot: bool = False):
    """Main function to run backtest with JSON configuration."""
    config = load_config(config_path)
    return run_vectorbt_backtest(df, symbol, config, use_lstm, plot, config_path=config_path)

if __name__ == "__main__":
    config_path = os.path.join(CONFIG_DIR, "config.json")
    symbol = "BTCUSDT"
    data_path = os.path.join(DATA_DIR, "BTCUSDT_1m_2025-06-21:2025-06-28.csv")
    df = pd.read_csv(data_path, parse_dates=['timestamp'], index_col='timestamp')
    portfolios, best_combo, best_return, best_entries, best_exits, lstm_predictions, plot_filepath = main(
        df, symbol, config_path, use_lstm=False, plot=True
    )

__all__ = ['run_vectorbt_backtest', 'load_config', 'StyledFormatter']
