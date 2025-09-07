import vectorbt as vbt
import pandas as pd
import numpy as np
from itertools import product
from multiprocessing import Pool, cpu_count
from typing import Dict, Optional, Tuple
from pathlib import Path
import os
import json
import logging
import pickle
import torch
import time
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from tqdm import tqdm
import psutil
import gc
import re
from contextlib import contextmanager
from trading_bot.utils.helpers import setup_pytorch, INDICATOR_FUNCTIONS, INDICATOR_COLUMNS
from trading_bot.models.lstm import train_lstm_model
from dash_app.config.paths import DATA_DIR, RESULTS_DIR, PLOTS_DIR, CONFIG_DIR
from dash_app.config import settings

class StyledFormatter(logging.Formatter):
    def format(self, record):
        msg = record.getMessage()

        # 📋 Setup
        if "Backtest started" in msg:
            msg = f"\n========== 📈 BACKTEST STARTED ==========\n{msg}"
        elif "Config selected" in msg:
            msg = f"[CONFIG] ⚙️  {msg}"
        elif "Data loaded" in msg:
            msg = f"[DATA] 📦 {msg}"
        elif "Options summary" in msg:
            msg = f"[OPTIONS] 🧰 {msg}"

        # ⚙️ Engine
        elif "Engine status" in msg:
            msg = f"\n========== ⚙️ ENGINE STATUS ==========\n{msg}"
        elif "Param sweep summary" in msg:
            msg = f"🧪 {msg}"
        elif "Device info" in msg:
            msg = f"⚙️ {msg}"

        # 📈 Results
        elif "Combo entry stats" in msg:
            msg = f"🔥 {msg}"
        elif "Plot file saved" in msg:
            msg = f"💾 {msg}"
        elif "Results file saved" in msg:
            msg = f"📊 {msg}"
        elif "Backtest complete" in msg:
            msg = f"✅ {msg}"

        # 🌟 Strategy
        elif "Best strategy block" in msg:
            msg = f"\n========== 🌟 BEST STRATEGY ==========\n"
        elif "Summary table" in msg:
            msg = f"\n========== 🧾 BACKTEST SUMMARY ==========\n"


        # 💥 Errors
        elif "Error" in msg or "Failed" in msg:
            msg = f"💥 {msg}"

        return msg

def setup_logging(data_dir: str, log_level: str = "INFO"):
    """Configure logging with file and stream handlers."""
    os.makedirs(data_dir, exist_ok=True)

    formatter = StyledFormatter('%(message)s')

    logger = logging.getLogger()
    logger.handlers.clear()
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(os.path.join(data_dir, 'backtest.log'))
    file_handler.setFormatter(formatter)

    logger.addHandler(stream_handler)
    logger.addHandler(file_handler)
    
def load_config(config_path: str) -> Dict:
    """Load and validate JSON configuration file, falling back to settings.py if needed."""
    try:
        if os.path.exists(config_path):
            with open(config_path) as f:
                config = json.load(f)
            required_keys = ['entry_indicators', 'exit_indicators', 'plotting', 'paths']
            for key in required_keys:
                if key not in config:
                    raise ValueError(f"Config missing required key: {key}")
            # Validate MACD parameters
            for ind in config['entry_indicators'] + config['exit_indicators']:
                if ind['name'] == 'MACD':
                    fast_max = max(ind['params']['fastperiod'])
                    slow_min = ind['params']['slowperiod'][0]  # Use start of range as min
                    if fast_max >= slow_min:
                        raise ValueError(f"Invalid MACD params: max fastperiod ({fast_max}) must be less than min slowperiod ({slow_min})")
        else:
            logging.warning(f"Config file {config_path} not found, using settings.py defaults")
            config = {
                'entry_indicators': settings.INDICATORS['entry_indicators'],
                'exit_indicators': settings.INDICATORS['exit_indicators'],
                'rsi_threshold': settings.INDICATORS['rsi_threshold'],
                'lstm': settings.LSTM_PARAMS,
                'plotting': {
                    'template': settings.PLOT_TEMPLATE,
                    'height': settings.PLOT_HEIGHT,
                    'width': settings.PLOT_WIDTH
                },
                'paths': {
                    'data_dir': str(settings.DATA_DIR),
                    'results_dir': str(settings.RESULTS_DIR),
                    'plots_dir': str(settings.PLOTS_DIR)
                },
                'log_level': 'INFO',
                'multiprocessing_timeout': 300
            }
        return config
    except Exception as e:
        logging.error(f"Failed to load config from {config_path}: {e}")
        raise

def generate_param_combinations(config: Dict) -> list:
    """Generate parameter combinations with hashable keys, filtering invalid MACD parameters."""
    indicators = config['entry_indicators'] + [ind for ind in config['exit_indicators'] if ind not in config['entry_indicators']]
    param_lists = []
    for indicator in indicators:
        param_keys = list(indicator['params'].keys())
        param_values = []

        for val in indicator['params'].values():
            if isinstance(val, list):
                if len(val) == 3:
                    start, end, step = val
                    # Support int or float ranges
                    count = int((end - start) / step) + 1
                    expanded = [round(start + i * step, 10) for i in range(count)]
                    param_values.append(expanded)
                elif len(val) == 1:
                    param_values.append(val)  # scalar list
                else:
                    param_values.append(val)  # assume pre-expanded
            elif isinstance(val, (int, float)):
                param_values.append([val])  # wrap scalar
            else:
                param_values.append([val])
        param_combinations = list(product(*param_values))
        # 🧠 Bonus logging: track expansion per indicator
        combo_count = len(param_combinations)
        valid_combinations = []
        for combo in param_combinations:
            params = dict(zip(param_keys, combo))
            if indicator['name'] == 'MACD':
                if params.get('fastperiod', float('inf')) >= params.get('slowperiod', 0):
                    continue
            valid_combinations.append(params)
        param_lists.append([
            (indicator['name'], tuple(sorted(params.items())))
            for params in valid_combinations
        ])
    
    rsi_thresholds = config.get('rsi_threshold', [None])
    if rsi_thresholds != [None]:
        rsi_values = list(range(rsi_thresholds[0], rsi_thresholds[1] + 1, rsi_thresholds[2]))
    else:
        rsi_values = [None]
    
    all_combinations = []
    for combo in product(*param_lists):
        for rsi in rsi_values:
            all_combinations.append((combo, rsi))
    
    return all_combinations

def compute_indicator(df: pd.DataFrame, indicator: Dict, params: Dict, cache: Dict = None, smoothed_indicators: Optional[set] = None) -> Dict[str, pd.Series]:
    # === Optimization #7: Define noisy indicators to smooth ===
    NOISY_INDICATORS = {
        'RSI', 'RSID', 'RSIK', 'CCI', 'WILLR', 'STOCH', 'STOCHRSI',
        'MOM', 'ROC', 'ROCP', 'ROCR', 'TRIX', 'ULTOSC', 'CMO',
        'ADOSC', 'PPO', 'MomentumSlope'
    }

    """Compute indicator series with caching."""
    cache_key = (indicator['name'], frozenset(params.items()))
    if cache and cache_key in cache:
        return cache[cache_key]
    
    func = INDICATOR_FUNCTIONS[indicator['function']]
    required_cols = INDICATOR_COLUMNS[indicator['function']]
    
    if not all(col in df.columns for col in required_cols):
        return {}
    
    args = [df[col].values for col in required_cols] + list(params.values())
    
    try:
        result = func(*args)
        if len(result) == 0:  # Handle empty result from calculate_macd_talib
            return {}
    except Exception as e:
        return {}
    
    param_str = '_'.join(f"{k}_{str(v).replace('.', '_')}" for k, v in params.items())
    if 'output_names' in indicator:
        output_names = indicator['output_names']
        if not isinstance(result, tuple) or len(result) != len(output_names):
            return {}
        series_dict = {}
        for name, arr in zip(output_names, result):
            if arr.size > 0:
                raw_series = pd.Series(arr, index=df.index).ffill()
                if indicator['name'].upper() in NOISY_INDICATORS:
                    raw_series = raw_series.rolling(window=5).mean().ffill()
                    if smoothed_indicators is not None:
                        smoothed_indicators.add(indicator['name'].upper())
                        logging.info(f"Smoothing applied to {indicator['name'].upper()} → {name} with params {params}")
                series_dict[f"{indicator['name']}_{name}_{param_str}"] = raw_series


    else:
        raw_series = pd.Series(result, index=df.index).ffill()

        # === Optimization #7: Auto-smooth noisy indicators ===
        if indicator['name'].upper() in NOISY_INDICATORS:
            raw_series = raw_series.rolling(window=5).mean().ffill()
            if smoothed_indicators is not None:
                smoothed_indicators.add(indicator['name'].upper())



        series_dict = {f"{indicator['name']}_{param_str}": raw_series}
    
    if cache is not None:
        cache[cache_key] = series_dict
    return series_dict

def build_feature_tensor_from_config(config: dict, df: pd.DataFrame) -> np.ndarray:
    from trading_bot.utils.helpers import INDICATOR_FUNCTIONS, INDICATOR_COLUMNS
    from sklearn.preprocessing import MinMaxScaler

    feature_series_list = []

    # Core engineered features 💥
    if 'close' in df.columns:
        feature_series_list.append(df['close'].ffill().bfill())
    if 'volume' in df.columns:
        feature_series_list.append(df['volume'].ffill().bfill())
    df['volatility'] = df['close'].rolling(window=14).std().ffill().bfill()
    feature_series_list.append(df['volatility'])

    df['hour_norm'] = df.index.to_series().dt.hour / 23.0
    feature_series_list.append(df['hour_norm'].ffill().bfill())

    df['RSI_14'] = df['close'].rolling(window=14).apply(lambda x: (x.diff().gt(0).sum() / len(x)) * 100).ffill().bfill()
    df['MACD_diff_12_26_9'] = df['close'].ewm(span=12).mean() - df['close'].ewm(span=26).mean()
    df['MACD_diff_12_26_9'] = df['MACD_diff_12_26_9'].ffill().bfill()

    feature_series_list.append(df['RSI_14'])
    feature_series_list.append(df['MACD_diff_12_26_9'])

    # Strategy indicators from config 🎯
    all_indicators = config['entry_indicators'] + [
        ind for ind in config['exit_indicators'] if ind not in config['entry_indicators']
    ]

    for indicator in all_indicators:
        try:
            func = INDICATOR_FUNCTIONS[indicator['function']]
            required_cols = INDICATOR_COLUMNS[indicator['function']]
            if not all(col in df.columns for col in required_cols):
                continue

            args = [df[col].values for col in required_cols] + list(indicator['params'].values())
            result = func(*args)
            if not result or len(result) == 0:
                continue

            if isinstance(result, tuple):
                for arr in result:
                    s = pd.Series(arr, index=df.index).ffill().bfill()
                    feature_series_list.append(s)
            else:
                s = pd.Series(result, index=df.index).ffill().bfill()
                feature_series_list.append(s)

        except Exception:
            continue

    if len(feature_series_list) == 0:
        raise ValueError("❌ No valid features found to build LSTM tensor")

    feature_matrix = pd.concat(feature_series_list, axis=1)
    scaler = MinMaxScaler()
    scaled = scaler.fit_transform(feature_matrix.values)

    return scaled

def apply_condition(indicator_df: pd.DataFrame, condition_template: str, indicator: Dict, params: Dict, rsi_threshold: Optional[float] = None) -> pd.Series:
    """Apply the condition to generate a boolean series using a template."""
    param_str = '_'.join(f"{k}_{str(v).replace('.', '_')}" for k, v in params.items())

    try:
        # Build sanitized parameter string
        param_str = '_'.join(f"{k}_{str(v).replace('.', '_')}" for k, v in params.items())

        # Initialize dictionary for template substitution
        series_names = {}

        # Add output series mappings
        if 'output_names' in indicator:
            for name in indicator['output_names']:
                series_names[name] = f"{indicator['name']}_{name}_{param_str}"
        else:
            series_names[indicator['name']] = f"{indicator['name']}_{param_str}"

        # Add static references like 'close'
        series_names['close'] = 'close'  # this matches indicator_df['close']

        # Format the condition string
        try:
            condition = condition_template.format(**series_names)
        except KeyError as e:
            return pd.Series(False, index=indicator_df.index)

    except KeyError as e:
        return pd.Series(False, index=indicator_df.index)

    if rsi_threshold is not None and 'rsi_threshold' in condition:
        condition = condition.replace('rsi_threshold', str(float(rsi_threshold)))  # Ensure numeric conversion

    for name in series_names.values():
        if name not in indicator_df.columns:
            return pd.Series(False, index=indicator_df.index)

    try:
        # Rewrite natural language condition if needed
        condition = rewrite_condition(condition)

        # Evaluate final condition
        local_vars = indicator_df.to_dict('series')
        result = eval(condition, {}, local_vars)

        return pd.Series(result).astype(bool).fillna(False)
    except Exception as e:
        return pd.Series(False, index=indicator_df.index)
    
def rewrite_condition(condition_str: str) -> str:
    import re

    # Detects "VAR decreases"
    m = re.match(r"^(\w+)\s+decreases$", condition_str)
    if m:
        var = m.group(1)
        return f"{var}.iloc[-1] < {var}.iloc[-2]"

    # Detects "VAR increases"
    m = re.match(r"^(\w+)\s+increases$", condition_str)
    if m:
        var = m.group(1)
        return f"{var}.iloc[-1] > {var}.iloc[-2]"

    # Detects "IND crosses above VALUE"
    m = re.match(r"^(\w+)\s+crosses above\s+([0-9.]+)$", condition_str)
    if m:
        var, level = m.groups()
        return f"({var} > {level}) & ({var}.shift(1) <= {level})"

    # Detects "IND crosses below VALUE"
    m = re.match(r"^(\w+)\s+crosses below\s+([0-9.]+)$", condition_str)
    if m:
        var, level = m.groups()
        return f"({var} < {level}) & ({var}.shift(1) >= {level})"

    # Default: return original
    return condition_str

def combine_signals(signals: list, logic: str) -> pd.Series:
    """Combine multiple boolean signals using the specified logic."""
    if not signals or not signals[0].index.size:
        return pd.Series(False, index=signals[0].index if signals else None)
    if logic.upper() == "AND":
        return pd.concat(signals, axis=1).all(axis=1)
    elif logic.upper() == "OR":
        return pd.concat(signals, axis=1).any(axis=1)
    else:
        raise ValueError(f"Invalid logic: {logic}")

@contextmanager
def pool_context(*args, **kwargs):
    """Context manager for multiprocessing Pool with proper cleanup."""
    pool = Pool(*args, **kwargs)
    try:
        yield pool
    finally:
        pool.close()
        pool.join()

def run_backtest_helper(args: Tuple[Tuple, pd.DataFrame, Optional[pd.Series], Optional[float], Dict, set]) -> Tuple[Tuple, pd.Series, pd.Series, Dict, Optional[float], set]:
    """Helper function for backtesting a single parameter combination with local cache."""
    param_combo, df, lstm_signals, rsi_threshold, indicators_dict, smoothing_log_buffer = args
    indicator_series = {}
    local_cache = {}  # Local cache for this process
    
    for name, params_tuple in param_combo:
        indicator = indicators_dict.get(name)
        if not indicator:
            continue
        params = dict(params_tuple)
        series_dict = compute_indicator(df, indicator, params, cache=local_cache, smoothed_indicators=smoothing_log_buffer)
        if not series_dict:
            continue
        indicator_series.update(series_dict)
    
    if not indicator_series:
        return param_combo, pd.Series(False, index=df.index), pd.Series(False, index=df.index), {}, rsi_threshold, set()
    
    indicator_df = pd.DataFrame(indicator_series)
    indicator_df['close'] = df['close']
    
    entry_signals = []
    exit_signals = []
    for name, params_tuple in param_combo:
        indicator = indicators_dict.get(name)
        if not indicator:
            continue
        params = dict(params_tuple)
        condition_template = indicator['condition_template']
        signal = apply_condition(indicator_df, condition_template, indicator, params, rsi_threshold)
        if indicator['type'] in ['entry', 'both']:
            entry_signals.append(signal)
        if indicator['type'] in ['exit', 'both']:
            exit_signals.append(signal)
    
    entry_logic = next((indicators_dict[name].get('entry_logic', 'AND') for name, _ in param_combo), 'AND')
    exit_logic = next((indicators_dict[name].get('exit_logic', 'AND') for name, _ in param_combo), 'AND')
    entries = combine_signals(entry_signals, entry_logic)
    exits = combine_signals(exit_signals, exit_logic)
    
    if lstm_signals is not None:
        entries = entries & lstm_signals
        exits = exits & ~lstm_signals
    
    if entries.isnull().any() or exits.isnull().any():
        return param_combo, pd.Series(False, index=df.index), pd.Series(False, index=df.index), {}, rsi_threshold, set()
    
    return param_combo, entries, exits, indicator_series, rsi_threshold, smoothing_log_buffer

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

def chunk_list(lst, chunk_size):
    """Split list into chunks."""
    for i in range(0, len(lst), chunk_size):
        yield lst[i:i + chunk_size]

def run_vectorbt_backtest(
    df: pd.DataFrame,
    symbol: str,
    config: Dict,
    use_lstm: bool = False,
    plot: bool = False,
    config_path=None
) -> Tuple[Dict[tuple, vbt.Portfolio], list, float, pd.Series, pd.Series, Optional[pd.Series], Optional[str], Optional[go.Figure]]:
    """Run vectorbt backtest with dynamic indicators and optimized multiprocessing."""
    setup_logging(config['paths']['data_dir'], config.get('log_level', 'INFO'))
    logging.info(f"Starting dynamic backtest for {symbol}")
    werk_logger = logging.getLogger('werkzeug')
    original_level = werk_logger.level
    werk_logger.setLevel(logging.ERROR)
    device = setup_pytorch()  # Note: For ROCm, ensure PyTorch is built with ROCm support and set device='cuda' if available
    logging.info("")  # This inserts a blank line into the log
    #Backtest Started Log
    config_name = Path(config_path).stem if config_path else "Unknown"
    logging.info("Backtest started")
    logging.info(f"Config selected: {config_name}")
    logging.info(f"Data loaded: {symbol} with {len(df)} rows")
    logging.info(f"Options summary → Plot={'Enabled' if plot else 'Disabled'} | LSTM={'Enabled' if use_lstm else 'Disabled'}")
    logging.info("🔸" * 30)  # Emoji divider
    param_combinations = generate_param_combinations(config)
    smoothing_log_buffer = set()

    num_processes = min(max(1, cpu_count() // 4), len(param_combinations))
    mem = psutil.virtual_memory()
    base_batch_size = max(1, len(param_combinations) // (num_processes * 2))
    batch_size = min(base_batch_size, int((mem.available / 1e6) // max(1, len(df) // 1000)))

    logging.info(f"Param sweep summary: {len(param_combinations)} combos across {num_processes} processes (batch size: {batch_size})")

    logging.info("")  # This inserts a blank line into the log

    entry_indicators = config['entry_indicators']
    exit_indicators = config['exit_indicators']
    lstm_config = config.get('lstm', {})
    plot_config = config['plotting']
    paths = config['paths']
    timeout = config.get('multiprocessing_timeout', 300)
    
    all_indicators = entry_indicators + [ind for ind in exit_indicators if ind not in entry_indicators]
    indicators_dict = {ind['name']: ind for ind in all_indicators}
    required_columns = set().union(*[INDICATOR_COLUMNS[ind['function']] for ind in all_indicators])
    if not all(col in df.columns for col in required_columns):
        raise ValueError(f"DataFrame missing required columns: {required_columns}")
    
    lookbacks = []

    for ind in all_indicators:
        for val in ind.get("params", {}).values():
            try:
                if isinstance(val, list):
                    if len(val) == 3:
                        _, end, _ = val
                        lookbacks.append(float(end))
                    elif len(val) == 1:
                        lookbacks.append(float(val[0]))
                    else:
                        lookbacks.extend([float(v) for v in val if isinstance(v, (int, float))])
                elif isinstance(val, (int, float)):
                    lookbacks.append(float(val))
            except Exception as e:
                logging.warning(f"Could not parse lookback from param: {val} → {e}")

    max_lookback = max(lookbacks, default=0)
    
    lstm_signals = None
    lstm_predictions = None

    if use_lstm:
        max_lookback = max(max_lookback, max(lstm_config.get('lookback', [10, 11, 1])))
    if len(df) < max_lookback:
        raise ValueError(f"Insufficient data for calculations: {len(df)} rows")
    
    if use_lstm:
        logging.info(f"Training LSTM model for {symbol}")

        # === 🧠 Multi-Feature Construction ===
        df['RSI_14'] = df['close'].rolling(window=14).apply(lambda x: (x.diff().gt(0).sum() / len(x)) * 100)
        df['MACD_diff_12_26_9'] = df['close'].ewm(span=12).mean() - df['close'].ewm(span=26).mean()
        df['volatility'] = df['close'].rolling(window=14).std()
        df['hour_norm'] = df.index.to_series().dt.hour / 23.0

        # === 🧼 Fill missing values to prevent NaNs ===
        df['RSI_14'] = df['RSI_14'].ffill().bfill()
        df['MACD_diff_12_26_9'] = df['MACD_diff_12_26_9'].ffill().bfill()
        df['volatility'] = df['volatility'].ffill().bfill()
        df['hour_norm'] = df['hour_norm'].ffill().bfill()

        feature_data = build_feature_tensor_from_config(config, df)

        if np.isnan(feature_data).any():
            logging.error("❌ NaNs detected in feature_data — skipping LSTM training.")
            lstm_predictions = pd.Series(False, index=df.index)
            lstm_signals = pd.Series(False, index=df.index)
        else:
            lookback_combinations = list(product(*[range(start, end + 1, step) for start, end, step in lstm_config.values()]))
            best_lstm_return = -np.inf
            lstm_predictions = pd.Series(False, index=df.index)
            lstm_signals = pd.Series(False, index=df.index)

            for idx, (lookback, epochs, batch_size) in enumerate(tqdm(lookback_combinations[:5], desc="🚀 LSTM Training Sweep")):
                logging.info(f"🔄 Training LSTM combo {idx+1}/{len(lookback_combinations)} → lookback={lookback}, epochs={epochs}, batch_size={batch_size}")

                try:
                    result = train_lstm_model(
                        feature_data,
                        lookback=lookback,
                        epochs=epochs,
                        batch_size=batch_size,
                        early_stopping_patience=5
                    )

                    preds = result["predictions"]
                    lb    = result["lookback"]

                    if lb + len(preds) <= len(df):
                        temp_predictions = pd.Series(np.nan, index=df.index)
                        temp_predictions.iloc[lb:lb + len(preds)] = preds.flatten()

                        temp_signals = (temp_predictions > df['close']).astype(bool).fillna(False)

                        combo = generate_param_combinations(config)[0][0]
                        helper_result = run_backtest_helper((combo, df, temp_signals, None, indicators_dict, smoothing_log_buffer))

                        if not isinstance(helper_result, tuple) or len(helper_result) != 6:
                            raise ValueError("run_backtest_helper returned invalid format")

                        _, entries, exits, _, _, _ = helper_result
                        portfolio = vbt.Portfolio.from_signals(df['close'], entries, exits, init_cash=10000, freq='1d')
                        total_return = portfolio.total_return()

                        if total_return > best_lstm_return:
                            best_lstm_return = total_return
                            lstm_predictions = temp_predictions
                            lstm_signals = temp_signals

                        logging.info(f"✅ Combo {idx+1} → Return {total_return:.4f}")

                    else:
                        logging.warning("Skipping: lookback + predictions > df length")

                except Exception as e:
                    logging.error(f"💥 LSTM combo {idx+1} failed: {e}")
                    continue

                gc.collect()
                torch.cuda.empty_cache()
    
        num_processes = min(max(1, cpu_count() // 4), len(param_combinations))
    mem = psutil.virtual_memory()
    base_batch_size = max(1, len(param_combinations) // (num_processes * 2))
    batch_size = min(base_batch_size, int((mem.available / 1e6) // max(1, len(df) // 1000)))
    
    portfolios = {}
    entries_dict = {}
    exits_dict = {}
    indicators_dict_results = {}

    # === Optimization #9: Signal Stacking ===
    stack_threshold = 2  # Require at least 2 indicators to agree

    # === Optimization #4: Multi-Timeframe Confirmation ===
    df_4h = df.resample('4h').agg({'close': 'last'}).ffill()
    ema_4h = df_4h['close'].ewm(span=20).mean()
    ema_4h_aligned = ema_4h.reindex(df.index, method='ffill')
    mtf_confirm = df['close'] > ema_4h_aligned  # Confirm uptrend on higher timeframe

    # === Optimization #5: Volume Surge Filter ===
    if 'volume' in df.columns:
        vol_avg = df['volume'].rolling(window=50).mean()
        vol_surge = df['volume'] > 1.5 * vol_avg

        # === Optimization #6: Crash Protection Logic ===
        rolling_return = df['close'].pct_change(periods=15)
        crash_mask = rolling_return > -0.03  # allow entries only if no recent crash

        # === Optimization #8: Time-of-Day Bias ===
        allowed_hours = set(range(9, 17))  # 9 AM to 4 PM
        hour_mask = df.index.to_series().dt.hour.isin(allowed_hours)

    else:
        vol_surge = pd.Series(True, index=df.index)  # fallback if no volume data


    # 🔢 Calculate total batch count
    total_batches    = len(list(chunk_list(param_combinations, batch_size)))
    batch_iterator   = chunk_list(param_combinations, batch_size)
    global_start     = time.time()
    smoothed_indicators_logged = set()  # Track which indicators have already been logged

    for i, batch in enumerate(tqdm(
        batch_iterator,
        total=total_batches,
        desc="🔄 Processing Batches",
        unit="batch",
        dynamic_ncols=True,
        leave=False,
        bar_format="{l_bar}{bar} [{percentage:3.0f}%] ETA: {remaining}s"
    )):     
        batch_start       = time.time()

        # 🌐 Your batch processing logic goes here

        elapsed_total     = time.time() - global_start
        percent_complete  = round(((i + 1) / total_batches) * 100, 2)
        est_total_time    = elapsed_total / ((i + 1) / total_batches)
        est_remaining     = est_total_time - elapsed_total

        logging.info(
            f"✅ Batch {i+1}/{total_batches} [{percent_complete}%] ⏱ ETA: {est_remaining:.2f}s"
        )

        mem = psutil.virtual_memory()
        if mem.percent > 85:
            while mem.percent > 75:
                time.sleep(3)
                mem = psutil.virtual_memory()
        
        with pool_context(processes=num_processes, maxtasksperchild=10) as pool:
            try:
                results = pool.map(run_backtest_helper, [(combo, df, lstm_signals, rsi, indicators_dict, smoothing_log_buffer) for combo, rsi in batch], chunksize=1)
                # ✅ Log smoothing only once per indicator (after first batch)
                if i == 0:
                    newly_smoothed = set()
                    for result in results:
                        if len(result) == 6:
                            _, _, _, _, _, smoothed = result
                            newly_smoothed.update(smoothed)
                    for ind in sorted(newly_smoothed - smoothed_indicators_logged):
                        logging.info(f"🧼 Smoothing applied to: {ind}")
                    smoothed_indicators_logged.update(newly_smoothed)

                for result in results:
                    try:
                        combo, entries, exits, ind_series, rsi, smoothed = result
                        if entries.sum() == 0 and exits.sum() == 0:
                            continue

                        combo_name = ' + '.join([name for name, _ in combo])
                        prev_entries = entries.copy()

                        # === Optimization #9: Signal Stacking — require multiple indicators to agree
                        stack_mask = pd.Series(True, index=df.index)
                        if config.get("use_signal_stacking", True) and isinstance(ind_series, dict) and ind_series:
                            stacked_signals = pd.DataFrame(ind_series).astype(bool)
                            if not stacked_signals.empty:
                                stack_count = stacked_signals.sum(axis=1)
                                stack_mask = stack_count >= stack_threshold
                        entries = entries & stack_mask
                        exits = exits & stack_mask

                        # === Optimization #2: Volatility Filter — exclude low volatility zones
                        if config.get("use_volatility_filter", True):
                            atr = df['close'].rolling(window=14).std()
                            atr_mean = atr.rolling(window=50).mean()
                            vol_filter = atr < 2 * atr_mean
                            entries = entries & vol_filter
                            exits = exits & vol_filter

                        # === Optimization #3: Regime Detection — only trade in trending markets
                        is_trending = pd.Series(True, index=df.index)
                        if config.get("use_regime_filter", True):
                            adx = df['close'].rolling(window=14).std()
                            adx_mean = adx.rolling(window=50).mean()
                            adx_smooth = adx_mean.rolling(window=5).mean().ffill().bfill()
                            is_trending = adx_smooth > adx_smooth.mean()
                            entries = entries & is_trending
                            exits = exits & is_trending

                        # === Optimization #4: Multi-Timeframe Confirmation — confirm trend via 4h EMA
                        if config.get("use_mtf_confirm", True):
                            entries = entries & mtf_confirm
                            exits = exits & mtf_confirm

                        # === Optimization #5: Volume Surge Filter — entries during volume spikes
                        if config.get("use_volume_surge", True):
                            entries = entries & vol_surge
                            exits = exits & vol_surge

                        # === Optimization #6: Crash Protection — avoid recent dump zones
                        if config.get("use_crash_protection", True):
                            entries = entries & crash_mask
                            exits = exits & crash_mask

                        # === Optimization #8: Time-of-Day Bias — restrict trading to active hours
                        if config.get("use_hour_mask", True):
                            entries = entries & hour_mask
                            exits = exits & hour_mask

                        # === Optimization #1: Dynamic SL/TP using ATR — exit logic
                        atr = df['close'].rolling(window=14).std()
                        if config.get("use_trailing_exit", True):
                            sl = atr * 1.5
                            tp = atr * 2.5
                        else:
                            sl = None
                            tp = None

                        # === Optimization #3 (separate): Drawdown Guard — cancel trades if risk is too high
                        if config.get("drawdown_guard", True):
                            test_portfolio = vbt.Portfolio.from_signals(
                                close=df['close'],
                                entries=entries,
                                exits=exits,
                                init_cash=10000,
                                freq='1d'
                            )
                            if test_portfolio.max_drawdown() > 0.05:
                                entries[:] = False
                                exits[:] = False

                        portfolio = vbt.Portfolio.from_signals(
                            close=df['close'],
                            entries=entries,
                            exits=exits,
                            sl_stop=sl,
                            tp_stop=tp,
                            init_cash=10000,
                            freq='1d'
                        )
                        portfolios[(combo, rsi)] = portfolio

                        entries_dict[(combo, rsi)] = entries
                        exits_dict[(combo, rsi)] = exits
                        indicators_dict_results[(combo, rsi)] = ind_series
                    except Exception as e:
                        continue
            except Exception as e:
                continue
        
        gc.collect()
    
    if not portfolios:
        raise ValueError("No valid portfolios generated")
    
    best_combo = max(portfolios, key=lambda k: portfolios[k].total_return(), default=None)
    if best_combo is None:
        raise ValueError("No valid best combination found")
    best_portfolio = portfolios[best_combo]
    best_entries = entries_dict[best_combo]
    best_exits = exits_dict[best_combo]
    best_indicators = indicators_dict_results[best_combo]
    best_return = best_portfolio.total_return()
    
    
    plot_filepath = None
    plot_fig = None
    if plot:
        try:
            plot_fig = create_dynamic_plot(df, best_entries, best_exits, best_indicators, symbol, plot_config, best_combo[0], indicators_dict)
            Path(paths['plots_dir']).mkdir(parents=True, exist_ok=True)
            plot_filepath = os.path.join(paths['plots_dir'], f"backtest_{symbol}.html")
            plot_fig.write_html(plot_filepath)
        except Exception as e:
            logging.info(f"Plot creation failed: {e}")
    
    result_file = Path(paths['results_dir']) / f"results_{symbol}.pkl"
    Path(paths['results_dir']).mkdir(parents=True, exist_ok=True)
    with open(result_file, 'wb') as f:
        pickle.dump({
            'best_combo': best_combo[0],
            'rsi_threshold': best_combo[1],
            'best_return': best_return,
            'use_lstm': use_lstm,
            'plot_filepath': plot_filepath,
            'symbol': symbol,
        }, f)
    
    combo_names = [name for name, _ in best_combo[0]]
    params = [dict(p) for _, p in best_combo[0]]
    entry_count = best_entries.sum()
    exit_count = best_exits.sum()

    strategy_lines = '\n'.join(
        f"{name}({', '.join(f'{k}={v}' for k, v in param.items())})"
        for name, param in zip(combo_names, params)
    )

    elapsed = best_portfolio.wrapper.index[-1] - best_portfolio.wrapper.index[0]

    
    best_portfolio = portfolios[best_combo]
    best_return = best_portfolio.total_return() * 100
    
    summary_table = f"""
    ┌────────────────────────┬─────────────────────────────┐
    │ Symbol                 │ {symbol:<27} │
    │ Best Strategy          │ {' + '.join(combo_names):<27} │
    │ Entries / Exits        │ {f'{entry_count} / {exit_count}':<27} │
    │ Best Return            │ {f'+{best_return:.2f}%':<27} │
    │ Plot File              │ backtest_{symbol}.html       │
    │ Time Elapsed           │ {str(elapsed):<27} │
    └────────────────────────┴─────────────────────────────┘

    """

    # 🔥 Stylized log block

    logging.info("Best strategy block")
    logging.info(strategy_lines)
    logging.info("Summary table")
    logging.info("\n" + summary_table)

    logging.info(f" Plot file saved: {plot_filepath}")
    logging.info(f" Results file saved: {result_file}")
    logging.info(f"💸🤑💰 Final Return: +{best_return:.2f}%")

    werk_logger.setLevel(original_level)

    csv_path = os.path.join("/home/isaac/hf/Quantum/dash/MT5/MT5/drive_c/Program Files/MetaTrader 5/MQL5/Files", f"{config_name}.csv")
    export_trades_to_csv(best_entries, best_exits, df, symbol, csv_path)
    logging.info(f"🧾 Trade CSV exported: {csv_path}")

    return portfolios, best_combo[0], best_return, best_entries, best_exits, lstm_predictions, plot_filepath, plot_fig

def export_trades_to_csv(entries: pd.Series, exits: pd.Series, df: pd.DataFrame, symbol: str, filepath: str):
    trades = []
    ticket_counter = 10000  # Starting ticket ID

    entry_times = entries[entries].index
    exit_times = exits[exits].index

    paired_exits = iter(exit_times)

    for entry_time in entry_times:
        try:
            exit_time = next(paired_exits)
            entry_price = df.loc[entry_time, 'close']
            exit_price = df.loc[exit_time, 'close']

            trade_type = "Buy" if entry_price < exit_price else "Sell"
            volume = 1.0  # Customize if needed
            sl = round(entry_price * 0.98, 2)
            tp = round(entry_price * 1.02, 2)
            profit = round((exit_price - entry_price) * volume, 2) if trade_type == "Buy" else round((entry_price - exit_price) * volume, 2)

            trades.append({
                "Symbol": symbol,
                "Ticket": ticket_counter,
                "Time": entry_time.strftime("%Y-%m-%d %H:%M:%S"),
                "Type": trade_type,
                "Volume": volume,
                "Price": round(entry_price, 2),
                "S / L": sl,
                "T / P": tp,
                "Profit": profit
            })

            ticket_counter += 1
        except StopIteration:
            break

    pd.DataFrame(trades).to_csv(filepath, index=False)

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
