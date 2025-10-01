import pandas as pd
import logging
import torch
import numpy as np

# Imports from backtester for signal logic
from trading_bot.backtest.backtester.compute_indicator import compute_indicator
from trading_bot.backtest.backtester.apply_condition import apply_condition
from trading_bot.backtest.backtester.combine_signals import combine_signals
from trading_bot.backtest.backtester.rewrite_condition import rewrite_condition
from trading_bot.backtest.backtester.build_feature_tensor_from_config import build_feature_tensor_from_config
from trading_bot.models.lstm import train_lstm_model, IsaacLSTM  # Use IsaacLSTM

def setup_pytorch():
    import torch
    return 'cuda' if torch.cuda.is_available() else 'cpu'

def generate_signal(df_latest, csv_path, config):
    """Generate a trading signal using imported backtester logic (indicators, conditions, signals).
    
    Args:
        df_latest (pd.DataFrame): Latest DataFrame from MT5 (single row, timestamp index).
        csv_path (str): Path to the CSV file containing historical data.
        config (dict): Full config with backtester-derived trading_parameters (best_combo, indicators_dict, etc.).
    
    Returns:
        tuple: (signal, close_price, qty) or (None, None, None) if no signal or insufficient data.
    """
    logging.debug("Starting signal generation for CSV: %s using backtester logic", csv_path)
    
    # Load historical data from CSV (for lookback)
    historical_df = pd.DataFrame()
    try:
        if pd.io.common.file_exists(csv_path):
            historical_df = pd.read_csv(csv_path, sep=';', parse_dates=True, index_col=0)  # Assume index is timestamp
            logging.debug("Loaded %d historical rows from %s", len(historical_df), csv_path)
    except Exception as e:
        logging.warning("Error reading CSV %s: %s", csv_path, e)
    
    # Append latest data (ensure compatibility)
    if not df_latest.empty:
        df = pd.concat([historical_df, df_latest])
        df = df[~df.index.duplicated(keep='last')]  # Dedup
    else:
        logging.error("Input DataFrame is empty")
        return None, None, None
    
    # Extract backtester config elements
    trading_params = config['trading_parameters']
    best_combo = trading_params['best_combo']
    rsi_threshold = trading_params.get('rsi_threshold')
    indicators_dict = {ind['name']: ind for ind in trading_params.get('entry_indicators', []) + trading_params.get('exit_indicators', [])}
    use_lstm = trading_params.get('use_lstm', False)
    lstm_params = trading_params.get('lstm_params', {'lookback': 60, 'epochs': 10, 'batch_size': 32})
    entry_logic = trading_params['entry_logic']
    exit_logic = trading_params['exit_logic']
    
    # Compute indicators using backtester function
    indicator_series = {}
    cache = {}  # Local cache
    smoothing_log_buffer = set()
    for ind in best_combo:
        name = ind['name']
        params = ind['params']
        indicator = indicators_dict.get(name)
        if indicator:
            series_dict = compute_indicator(df, indicator, params, cache=cache, smoothed_indicators=smoothing_log_buffer)
            indicator_series.update(series_dict)
    
    if not indicator_series:
        logging.warning("No indicators computed")
        return None, None, None
    
    indicator_df = pd.DataFrame(indicator_series)
    indicator_df['close'] = df['close']
    
    # Apply conditions and combine signals using backtester functions
    entry_signals = []
    exit_signals = []
    for ind in best_combo:
        name = ind['name']
        params = ind['params']
        indicator = indicators_dict.get(name)
        if indicator:
            condition_template = indicator['condition_template']
            signal = apply_condition(indicator_df, condition_template, indicator, params, rsi_threshold)
            if indicator['type'] in ['entry', 'both']:
                entry_signals.append(signal)
            if indicator['type'] in ['exit', 'both']:
                exit_signals.append(signal)
    
    entries = combine_signals(entry_signals, entry_logic)
    exits = combine_signals(exit_signals, exit_logic)
    
    # LSTM filtering if enabled
    lstm_signals = None
    if use_lstm:
        device = setup_pytorch()
        feature_tensor = build_feature_tensor_from_config(config, df)
        logging.debug(f"device: {device}, feature_tensor shape: {feature_tensor.shape}")  # Moved after feature_tensor
        model_state = train_lstm_model(
            feature_tensor,
            lookback=lstm_params['lookback'],
            epochs=lstm_params['epochs'],
            batch_size=lstm_params['batch_size'],
            device=device
        )  # Returns dict with model
        lstm_model = model_state['model']  # Extract trained IsaacLSTM instance
        lstm_model.to(device)
        lstm_model.eval()
        logging.debug(f"model_state type: {type(model_state)}, model type: {type(lstm_model)}")
        with torch.no_grad():
            lstm_predictions = lstm_model(torch.tensor(feature_tensor, dtype=torch.float32).to(device)).cpu().numpy().flatten() > 0.5
            lstm_signals = pd.Series(lstm_predictions, index=df.index)
        entries = entries & lstm_signals
        exits = exits & ~lstm_signals
    
    # Get latest signals with conflict handling
    latest_entry = entries.iloc[-1]
    latest_exit = exits.iloc[-1]
    
    if latest_exit:  # Prioritize exit if both
        signal = 'sell'
    elif latest_entry:
        signal = 'buy'
    else:
        logging.info("No signal generated for latest bar")
        return None, None, None
    
    close_price = df['close'].iloc[-1]
    qty = 0.1  # Fixed quantity (customize if needed)
    
    logging.info("Generated %s signal using backtester logic: Entry=%s, Exit=%s, Close=%.2f, Qty=%.2f", signal, latest_entry, latest_exit, close_price, qty)
    return signal, close_price, qty