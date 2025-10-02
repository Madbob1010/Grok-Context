import sys
import os
sys.path.append(r'C:\Users\Jamie\dash')

import logging
logging.basicConfig(level=logging.DEBUG)
logging.getLogger('numba').setLevel(logging.WARNING)
import pandas as pd
import torch
import vectorbt as vbt

# Imports from backtester for signal logic
try:
    from trading_bot.backtest.backtester.compute_indicator import compute_indicator
    from trading_bot.backtest.backtester.apply_condition import apply_condition
    from trading_bot.backtest.backtester.combine_signals import combine_signals
    from trading_bot.backtest.backtester.build_feature_tensor_from_config import build_feature_tensor_from_config
    from trading_bot.models.lstm import train_lstm_model
    logging.debug("Backtester imports successful")
except ModuleNotFoundError as e:
    logging.error(f"Failed to import backtester modules: {e}")
    raise

def setup_pytorch():
    import torch
    return 'cuda' if torch.cuda.is_available() else 'cpu'

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalize a variety of possible column names to a consistent, lowercase schema:
    - high, low, open, close
    - tick_volume (equals Tick Volume / tick volume)
    - real_volume (Real Volume)
    - spread
    """
    if df is None or df.empty:
        return df

    df = df.copy()

    # Lowercase all and replace spaces with underscores for robustness
    df.columns = [c.lower().replace(' ', '_') for c in df.columns]

    return df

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
        if os.path.exists(csv_path):
            historical_df = pd.read_csv(csv_path, sep=';', parse_dates=True, index_col=0)  # Assume index is timestamp
            logging.debug("Loaded %d historical rows from %s", len(historical_df), csv_path)
    except Exception as e:
        logging.warning("Error reading CSV %s: %s", csv_path, e)
    
    # Append latest data (ensure compatibility)
    if not df_latest.empty:
        df = pd.concat([historical_df, df_latest])
        df = df[~df.index.duplicated(keep='last')]  # Dedup
        df = normalize_columns(df)
        logging.debug(f"DataFrame columns after concat and normalize: {df.columns.tolist()}")
    else:
        logging.error("Input DataFrame is empty")
        return None, None, None
    
    # Update required columns to match the normalized schema
    required_columns = [
        'open', 'high', 'low', 'close',
        'tick_volume', 'real_volume', 'spread'
    ]
    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        logging.error(f"Missing required columns in DataFrame: {missing_cols}. Got: {df.columns.tolist()}")
        return None, None, None
    trading_params = config['trading_parameters']
    best_combo = trading_params['best_combo']
    rsi_threshold = trading_params.get('rsi_threshold')
    logging.debug("Best combo: %s", best_combo)
    
    # Create indicators_dict from entry_indicators and exit_indicators
    indicators_dict = {ind['name']: ind for ind in trading_params.get('entry_indicators', []) + trading_params.get('exit_indicators', [])}
    logging.debug("Initial indicators_dict: %s", indicators_dict)
    
   
    
    use_lstm = trading_params.get('use_lstm', False)
    lstm_params = trading_params.get('lstm_params', {'lookback': 60, 'epochs': 10, 'batch_size': 32})
    entry_logic = trading_params['entry_logic']
    exit_logic = trading_params['exit_logic']
    signal_logic = trading_params.get('signal_logic', {})
    
    # Compute indicators using backtester function
    indicator_series = {}
    cache = {}  # Local cache
    smoothing_log_buffer = set()
    for ind in best_combo:
        name = ind['name']
        params = ind['params']
        indicator = indicators_dict.get(name)
        if indicator:
            try:
                series_dict = compute_indicator(df, indicator, params, cache=cache, smoothed_indicators=smoothing_log_buffer)
                logging.debug(f"Computed indicator {name} with params {params}: {series_dict.keys()}")
                indicator_series.update(series_dict)
            except Exception as e:
                logging.error(f"Failed to compute indicator {name}: {e}")
        else:
            logging.warning(f"Indicator {name} not found in indicators_dict")
    
    if not indicator_series:
        logging.warning("No indicators computed")
        return None, None, None
    
    indicator_df = pd.DataFrame(indicator_series)
    indicator_df['close'] = df['close']
    logging.debug(f"Indicator DataFrame columns: {indicator_df.columns.tolist()}")
    
    # Apply conditions and combine signals using backtester functions
    entry_signals = []
    exit_signals = []
    for ind in best_combo:
        name = ind['name']
        params = ind['params']
        indicator = indicators_dict.get(name)
        if indicator:
            condition_template = indicator['condition_template']
            try:
                signal = apply_condition(indicator_df, condition_template, indicator, params, rsi_threshold)
                if indicator['type'] in ['entry', 'both']:
                    entry_signals.append(signal)
                if indicator['type'] in ['exit', 'both']:
                    exit_signals.append(signal)
                logging.debug(f"Applied condition for {name}: {condition_template}")
            except Exception as e:
                logging.error(f"Failed to apply condition for {name}: {e}")
    
    entries = combine_signals(entry_signals, entry_logic)
    exits = combine_signals(exit_signals, exit_logic)
    
    # Apply additional signal logic from JSON (matching run_vectorbt_backtest.py)
    stack_threshold = signal_logic.get('stack_threshold', 2)
    stack_mask = pd.Series(True, index=df.index)
    if signal_logic.get('use_signal_stacking', True) and indicator_series:
        stacked_signals = pd.DataFrame(indicator_series).astype(bool)
        if not stacked_signals.empty:
            stack_count = stacked_signals.sum(axis=1)
            stack_mask = stack_count >= stack_threshold
    entries = entries & stack_mask
    exits = exits & stack_mask
    
    if signal_logic.get('volatility_filter', True):
        atr = df['close'].rolling(window=14).std()
        atr_mean = atr.rolling(window=50).mean()
        vol_filter = atr < 2 * atr_mean
        entries = entries & vol_filter
        exits = exits & vol_filter
    
    if signal_logic.get('regime_filter', True):
        adx = df['close'].rolling(window=14).std()
        adx_mean = adx.rolling(window=50).mean()
        adx_smooth = adx_mean.rolling(window=5).mean().ffill().bfill()
        is_trending = adx_smooth > adx_smooth.mean()
        entries = entries & is_trending
        exits = exits & is_trending
    
    if signal_logic.get('mtf_confirm', True):
        df_4h = df.resample('4h').agg({'close': 'last'}).ffill()
        ema_4h = df_4h['close'].ewm(span=20).mean()
        ema_4h_aligned = ema_4h.reindex(df.index, method='ffill')
        entries = entries & (df['close'] > ema_4h_aligned)
        exits = exits & (df['close'] > ema_4h_aligned)
    
    if signal_logic.get('volume_surge', True) and 'tick_volume' in df.columns:
        vol_avg = df['tick_volume'].rolling(window=50).mean()
        vol_surge = df['tick_volume'] > 1.5 * vol_avg
        entries = entries & vol_surge
        exits = exits & vol_surge
    
    if signal_logic.get('crash_protection', True):
        rolling_return = df['close'].pct_change(periods=15)
        crash_mask = rolling_return > -0.03
        entries = entries & crash_mask
        exits = exits & crash_mask
    
    if signal_logic.get('hour_mask', True):
        allowed_hours = set(range(9, 17))
        hour_mask = df.index.to_series().dt.hour.isin(allowed_hours)
        entries = entries & hour_mask
        exits = exits & hour_mask
    
    # LSTM filtering if enabled
    lstm_signals = None
    if use_lstm:
        device = setup_pytorch()
        feature_tensor = build_feature_tensor_from_config(config, df)
        logging.debug(f"device: {device}, feature_tensor shape: {feature_tensor.shape}")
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
    
    # Apply trailing exit and drawdown guard
    atr = df['close'].rolling(window=14).std()
    sl = atr * signal_logic.get('sl_multiplier', 1.5) if signal_logic.get('trailing_exit', True) else None
    tp = atr * signal_logic.get('tp_multiplier', 2.5) if signal_logic.get('trailing_exit', True) else None
    
    if signal_logic.get('drawdown_guard', True):
        try:
            test_portfolio = vbt.Portfolio.from_signals(
                close=df['close'],
                entries=entries,
                exits=exits,
                sl_stop=sl,
                tp_stop=tp,
                init_cash=10000,
                freq='1m'
            )
            if test_portfolio.max_drawdown() > signal_logic.get('drawdown_limit', 0.05):
                entries[:] = False
                exits[:] = False
        except Exception as e:
            logging.error(f"Drawdown guard check failed: {e}")
    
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