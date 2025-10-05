import vectorbt as vbt
import pandas as pd
import numpy as np
import logging
import json
import torch
import time
import gc
import psutil
import os
import re
import platform
from itertools import product
from multiprocessing import cpu_count
from tqdm import tqdm
from pathlib import Path
from typing import Dict, Optional, Tuple
import plotly.graph_objects as go
from dash_app.config.paths import HISTORY_DIR
from vectorbt.portfolio import Portfolio
from trading_bot.backtest.backtester.setup_logging import setup_logging
from trading_bot.backtest.backtester.generate_param_combinations import generate_param_combinations
from trading_bot.utils.helpers import setup_pytorch, INDICATOR_COLUMNS
from trading_bot.models.lstm import train_lstm_model
from trading_bot.backtest.backtester.build_feature_tensor_from_config import build_feature_tensor_from_config
from trading_bot.backtest.backtester.pool_context import pool_context
from trading_bot.backtest.backtester.run_backtest_helper import run_backtest_helper
from trading_bot.backtest.backtester.create_dynamic_plot import create_dynamic_plot
from trading_bot.backtest.backtester.chunk_list import chunk_list
from trading_bot.backtest.backtester.export_trades_to_csv import export_trades_to_csv

def safe_log(msg):
    """Log message, stripping non-ASCII chars on Windows to avoid encoding errors."""
    if platform.system() == 'Windows':
        msg = re.sub(r'[^\x00-\x7F]+', '', msg)  # ASCII-only for cp1252
    logging.info(msg)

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
    safe_log(f"Starting dynamic backtest for {symbol}")
    werk_logger = logging.getLogger('werkzeug')
    original_level = werk_logger.level
    werk_logger.setLevel(logging.ERROR)
    device = setup_pytorch()
    safe_log("")
    config_name = Path(config_path).stem if config_path else "Unknown"
    safe_log("Backtest started")
    safe_log(f"Config selected: {config_name}")
    safe_log(f"Data loaded: {symbol} with {len(df)} rows")
    safe_log(f"Options summary -> Plot={'Enabled' if plot else 'Disabled'} | LSTM={'Enabled' if use_lstm else 'Disabled'}")
    safe_log("-" * 30)

    cpu_before = psutil.cpu_percent()
    mem_before = psutil.virtual_memory().percent
    safe_log(f"Pre-backtest metrics: CPU {cpu_before}% | Memory {mem_before}%")

    param_combinations = generate_param_combinations(config)
    smoothing_log_buffer = set()

    num_processes = min(max(1, cpu_count() // 4), len(param_combinations))
    mem = psutil.virtual_memory()
    base_batch_size = max(1, len(param_combinations) // (num_processes * 2))
    batch_size = min(base_batch_size, int((mem.available / 1e6) // max(1, len(df) // 1000)))

    safe_log(f"Param sweep summary: {len(param_combinations)} combos across {num_processes} processes (batch size: {batch_size})")
    safe_log("")

    entry_indicators = config['entry_indicators']
    exit_indicators = config['exit_indicators']
    lstm_config = config.get('lstm', {})
    plot_config = config['plotting']
    paths = config['paths']
    timeout = config.get('multiprocessing_timeout', 300)

    all_indicators = entry_indicators + [ind for ind in exit_indicators if ind not in entry_indicators]
    indicators_dict = {ind['name']: ind for ind in all_indicators}
    logging.debug("Indicators dict: %s", indicators_dict)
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
                safe_log(f"Could not parse lookback from param: {val} -> {e}")

    max_lookback = max(lookbacks, default=0)

    lstm_signals = None
    lstm_predictions = None

    if use_lstm:
        safe_log(f"Training LSTM model for {symbol}")
        df['RSI_14'] = df['close'].rolling(window=14).apply(lambda x: (x.diff().gt(0).sum() / len(x)) * 100)
        df['MACD_diff_12_26_9'] = df['close'].ewm(span=12).mean() - df['close'].ewm(span=26).mean()
        df['volatility'] = df['close'].rolling(window=14).std()
        df['hour_norm'] = df.index.to_series().dt.hour / 23.0

        df['RSI_14'] = df['RSI_14'].ffill().bfill()
        df['MACD_diff_12_26_9'] = df['MACD_diff_12_26_9'].ffill().bfill()
        df['volatility'] = df['volatility'].ffill().bfill()
        df['hour_norm'] = df['hour_norm'].ffill().bfill()

        feature_data = build_feature_tensor_from_config(config, df)

        if np.isnan(feature_data).any():
            safe_log("NaNs detected in feature_data -- skipping LSTM training.")
            lstm_predictions = pd.Series(False, index=df.index)
            lstm_signals = pd.Series(False, index=df.index)
        else:
            lookback_combinations = list(product(*[range(start, end + 1, step) for start, end, step in lstm_config.values()]))
            best_lstm_return = -np.inf
            lstm_predictions = pd.Series(False, index=df.index)
            lstm_signals = pd.Series(False, index=df.index)

            for idx, (lookback, epochs, batch_size) in enumerate(tqdm(lookback_combinations[:5], desc="LSTM Training Sweep")):
                safe_log(f"Training LSTM combo {idx+1}/{len(lookback_combinations)} -> lookback={lookback}, epochs={epochs}, batch_size={batch_size}")

                try:
                    result = train_lstm_model(
                        feature_data,
                        lookback=lookback,
                        epochs=epochs,
                        batch_size=batch_size,
                        early_stopping_patience=5
                    )

                    preds = result["predictions"]
                    lb = result["lookback"]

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

                        safe_log(f"Combo {idx+1} -> Return {total_return:.4f}")

                    else:
                        safe_log("Skipping: lookback + predictions > df length")

                except Exception as e:
                    safe_log(f"LSTM combo {idx+1} failed: {e}")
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

    stack_threshold = 2

    df_4h = df.resample('4h').agg({'close': 'last'}).ffill()
    ema_4h = df_4h['close'].ewm(span=20).mean()
    ema_4h_aligned = ema_4h.reindex(df.index, method='ffill')
    mtf_confirm = df['close'] > ema_4h_aligned

    if 'volume' in df.columns:
        vol_avg = df['volume'].rolling(window=50).mean()
        vol_surge = df['volume'] > 1.5 * vol_avg
        rolling_return = df['close'].pct_change(periods=15)
        crash_mask = rolling_return > -0.03
        allowed_hours = set(range(9, 17))
        hour_mask = df.index.to_series().dt.hour.isin(allowed_hours)
    else:
        vol_surge = pd.Series(True, index=df.index)
        crash_mask = pd.Series(True, index=df.index)
        hour_mask = pd.Series(True, index=df.index)

    total_batches = len(list(chunk_list(param_combinations, batch_size)))
    batch_iterator = chunk_list(param_combinations, batch_size)
    global_start = time.time()
    smoothed_indicators_logged = set()

    for i, batch in enumerate(tqdm(
        batch_iterator,
        total=total_batches,
        desc="Processing Batches",
        unit="batch",
        dynamic_ncols=True,
        leave=False,
        bar_format="{l_bar}{bar} [{percentage:3.0f}%] ETA: {remaining}s"
    )):     
        batch_start = time.time()

        elapsed_total = time.time() - global_start
        percent_complete = round(((i + 1) / total_batches) * 100, 2)
        est_total_time = elapsed_total / ((i + 1) / total_batches)
        est_remaining = est_total_time - elapsed_total

        cpu_batch = psutil.cpu_percent()
        mem_batch = psutil.virtual_memory().percent
        safe_log(f"Batch {i+1}/{total_batches} [{percent_complete}%] ETA: {est_remaining:.2f}s")
        safe_log(f"Batch metrics: CPU {cpu_batch}% | Memory {mem_batch}% | Delta CPU {cpu_batch - cpu_before:+.2f}%")

        mem = psutil.virtual_memory()
        if mem.percent > 85:
            while mem.percent > 75:
                time.sleep(3)
                mem = psutil.virtual_memory()

        with pool_context(processes=num_processes, maxtasksperchild=10) as pool:
            try:
                results = pool.map(run_backtest_helper, [(combo, df, lstm_signals, rsi, indicators_dict, smoothing_log_buffer) for combo, rsi in batch], chunksize=1)
                if i == 0:
                    newly_smoothed = set()
                    for result in results:
                        if len(result) == 6:
                            _, _, _, _, _, smoothed = result
                            newly_smoothed.update(smoothed)
                    for ind in sorted(newly_smoothed - smoothed_indicators_logged):
                        safe_log(f"Smoothing applied to: {ind}")
                    smoothed_indicators_logged.update(newly_smoothed)

                for result in results:
                    try:
                        combo, entries, exits, ind_series, rsi, smoothed = result
                        if entries.sum() == 0 and exits.sum() == 0:
                            continue

                        combo_name = ' + '.join([name for name, _ in combo])
                        prev_entries = entries.copy()

                        stack_mask = pd.Series(True, index=df.index)
                        if config.get("use_signal_stacking", True) and isinstance(ind_series, dict) and ind_series:
                            stacked_signals = pd.DataFrame(ind_series).astype(bool)
                            if not stacked_signals.empty:
                                stack_count = stacked_signals.sum(axis=1)
                                stack_mask = stack_count >= stack_threshold
                        entries = entries & stack_mask
                        exits = exits & stack_mask

                        if config.get("use_volatility_filter", True):
                            atr = df['close'].rolling(window=14).std()
                            atr_mean = atr.rolling(window=50).mean()
                            vol_filter = atr < 2 * atr_mean
                            entries = entries & vol_filter
                            exits = exits & vol_filter

                        is_trending = pd.Series(True, index=df.index)
                        if config.get("use_regime_filter", True):
                            adx = df['close'].rolling(window=14).std()
                            adx_mean = adx.rolling(window=50).mean()
                            adx_smooth = adx_mean.rolling(window=5).mean().ffill().bfill()
                            is_trending = adx_smooth > adx_smooth.mean()
                            entries = entries & is_trending
                            exits = exits & is_trending

                        if config.get("use_mtf_confirm", True):
                            entries = entries & mtf_confirm
                            exits = exits & mtf_confirm

                        if config.get("use_volume_surge", True):
                            entries = entries & vol_surge
                            exits = exits & vol_surge

                        if config.get("use_crash_protection", True):
                            entries = entries & crash_mask
                            exits = exits & crash_mask

                        if config.get("use_hour_mask", True):
                            entries = entries & hour_mask
                            exits = exits & hour_mask

                        atr = df['close'].rolling(window=14).std()
                        if config.get("use_trailing_exit", True):
                            sl = atr * 1.5
                            tp = atr * 2.5
                        else:
                            sl = None
                            tp = None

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
                        safe_log(f"Error processing portfolio for combo {combo}: {e}")
                        continue
            except Exception as e:
                safe_log(f"Error in batch processing: {e}")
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
            safe_log(f"Plot file saved: {plot_filepath}")
        except Exception as e:
            safe_log(f"Plot creation failed: {e}")

    # Detailed results saving as JSON for live trading compatibility
    result_file = Path(paths['results_dir']) / f"results_{symbol}.json"
    Path(paths['results_dir']).mkdir(parents=True, exist_ok=True)
    
    # Construct detailed strategy config
    best_strategy_config = {
        "symbol": symbol,
        "entry_indicators": [
            {
                "name": ind["name"],
                "function": ind.get("function", "calculate_" + ind["name"].lower() + "_talib"),
                "params": ind.get("params", {}),
                "source": ind.get("source", "close" if ind["name"] == "WILLR" else "high_low_close_volume"),
                "condition_template": ind.get("condition_template", "{WILLR} > -20" if ind["name"] == "WILLR" else f"{{{ind['name']}}} > {{{ind['name']}}}.shift(1)"),
                "type": ind.get("type", "entry"),
                "plot": ind.get("plot", False)
            }
            for ind in config['entry_indicators']
            if ind['name'] in [name for name, _ in best_combo[0]]
        ],
        "exit_indicators": [
            {
                "name": ind["name"],
                "function": ind.get("function", "calculate_" + ind["name"].lower() + "_talib"),
                "params": ind.get("params", {}),
                "source": ind.get("source", "high_low_close" if ind["name"] == "WILLR" else "high_low_close_volume"),
                "condition_template": ind.get("condition_template", "{WILLR} > -20" if ind["name"] == "WILLR" else f"{{{ind['name']}}} > {{{ind['name']}}}.shift(1)"),
                "type": ind.get("type", "exit"),
                "plot": ind.get("plot", False)
            }
            for ind in config['exit_indicators']
            if ind['name'] in [name for name, _ in best_combo[0]]
        ],
        "rsi_threshold": best_combo[1] if isinstance(best_combo[1], (list, tuple)) else best_combo[1],
        "entry_logic": config.get("entry_logic", "AND"),
        "exit_logic": config.get("exit_logic", "AND"),
        "best_combo": [
            {"name": name, "params": dict(params)}
            for name, params in best_combo[0]
        ],
        "best_parameters": {
            name: dict(params) for name, params in best_combo[0]
        },
        "best_return": float(best_return),
        "use_lstm": use_lstm,
        "lstm": {
            k: [int(v[0]), int(v[1]), int(v[2])] if isinstance(v, (list, tuple)) else v
            for k, v in lstm_config.items()
        } if use_lstm else {},
        "signal_logic": {
            "buy_threshold": -20 if "WILLR" in [name for name, _ in best_combo[0]] else None,
            "sell_threshold": -80 if "WILLR" in [name for name, _ in best_combo[0]] else None,
            "stack_threshold": int(config.get("stack_threshold", 2)),
            "volatility_filter": config.get("use_volatility_filter", True),
            "regime_filter": config.get("use_regime_filter", True),
            "mtf_confirm": config.get("use_mtf_confirm", True),
            "volume_surge": config.get("use_volume_surge", True),
            "crash_protection": config.get("use_crash_protection", True),
            "hour_mask": config.get("use_hour_mask", True),
            "trailing_exit": config.get("use_trailing_exit", True),
            "drawdown_guard": config.get("use_drawdown_guard", True),
            "sl_multiplier": 1.5 if config.get("use_trailing_exit", True) else None,
            "tp_multiplier": 2.5 if config.get("use_trailing_exit", True) else None,
            "drawdown_limit": 0.05 if config.get("use_drawdown_guard", True) else None
        },
        "plot_filepath": str(plot_filepath) if plot_filepath else None,
        "plotting": {
            k: v for k, v in plot_config.items()
            if k in ["template", "height", "width"]
        },
        "paths": {
            k: str(v) for k, v in paths.items()
            if k in ["data_dir", "results_dir", "plots_dir"]
        },
        "log_level": config.get("log_level", "INFO"),
        "multiprocessing_timeout": config.get("multiprocessing_timeout", 300)
    }
    
    try:
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(best_strategy_config, f, indent=4, default=str)
        safe_log(f"Results saved as JSON: {result_file}")
    except Exception as e:
        safe_log(f"Error saving results JSON: {e}")

    combo_names = [name for name, _ in best_combo[0]]
    params = [dict(p) for _, p in best_combo[0]]
    entry_count = best_entries.sum()
    exit_count = best_exits.sum()

    strategy_lines = '\n'.join(
        f"{name}({', '.join(f'{k}={v}' for k, v in param.items())})"
        for name, param in zip(combo_names, params)
    )

    elapsed = best_portfolio.wrapper.index[-1] - best_portfolio.wrapper.index[0]
    best_return = best_portfolio.total_return() * 100

    summary_table = f"""
    +------------------------+-----------------------------+
    | Symbol                | {symbol:<27} |
    | Best Strategy         | {' + '.join(combo_names):<27} |
    | Entries / Exits       | {f'{entry_count} / {exit_count}':<27} |
    | Best Return           | {f'+{best_return:.2f}%':<27} |
    | Plot File             | backtest_{symbol}.html      |
    | Time Elapsed          | {str(elapsed):<27} |
    +------------------------+-----------------------------+
    """

    safe_log("Best strategy block")
    safe_log(strategy_lines)
    safe_log("Summary table")
    safe_log(summary_table)
    safe_log(f"Results file saved: {result_file}")
    safe_log(f"Final Return: +{best_return:.2f}%")

    Path(HISTORY_DIR).mkdir(parents=True, exist_ok=True)
    csv_path = os.path.join(HISTORY_DIR, f"{config_name}.csv")
    export_trades_to_csv(best_entries, best_exits, df, symbol, csv_path)
    safe_log(f"Trade CSV exported: {csv_path}")

    werk_logger.setLevel(original_level)

    cpu_after = psutil.cpu_percent()
    mem_after = psutil.virtual_memory().percent
    safe_log(f"Post-backtest metrics: CPU {cpu_after}% | Memory {mem_after}% | Total rows processed: {len(df) * len(param_combinations)}")

    return portfolios, best_combo[0], best_return, best_entries, best_exits, lstm_predictions, plot_filepath, plot_fig