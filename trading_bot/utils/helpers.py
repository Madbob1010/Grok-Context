import logging
import platform
import sys
import torch
from colorama import Fore, Style
from typing import Optional
import talib
import numpy as np


def setup_pytorch():
    """Initialize PyTorch with ROCm for LSTM model."""
    print(f"{Fore.MAGENTA}*** Initializing PyTorch with ROCm for AMD RX 7800XT...{Style.RESET_ALL}")
    try:
        torch_version = torch.__version__
        print(f"{Fore.CYAN}PyTorch version: {torch_version}{Style.RESET_ALL}")
        if torch.cuda.is_available():
            device = torch.device("cuda")
            print(f"{Fore.GREEN}[OK] PyTorch with ROCm setup complete: {torch.cuda.get_device_name(0)}{Style.RESET_ALL}")
            logging.info(f"✔ PyTorch with ROCm initialized on {torch.cuda.get_device_name(0)}")
            return True
        else:
            print(f"{Fore.YELLOW}[WARN] No GPU devices found, falling back to CPU.{Style.RESET_ALL}")
            logging.warning("No GPU devices found, using CPU.")
            return False
    except Exception as e:
        print(f"{Fore.RED}[ERROR] PyTorch with ROCm setup failed: {e}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}[INFO] Ensure ROCm is installed and AMD drivers are up-to-date.{Style.RESET_ALL}")
        logging.error(f"PyTorch with ROCm setup failed: {e}")
        return False         

       # Validation Function
def validate_indicator_output(name: str, result: any) -> bool:
    """Validate the output of an indicator."""
    print(f"\nValidating {name}...")
    try:
        if isinstance(result, tuple):
            arrays = result
        else:
            arrays = (result,)
        
        for i, arr in enumerate(arrays):
            if not isinstance(arr, np.ndarray):
                print(f"{Fore.RED}[ERROR] {name} output {i} is not a numpy array: {type(arr)}{Style.RESET_ALL}")
                return False
            
            nan_count = np.isnan(arr).sum()
            inf_count = np.isinf(arr).sum()
            print(f"{name} output {i} - NaN count: {nan_count}, Inf count: {inf_count}, Length: {arr.size}")
            
            if nan_count > 0:
                first_valid = np.where(~np.isnan(arr))[0]
                if len(first_valid) > 0:
                    first_valid_idx = first_valid[0]
                    if np.any(np.isnan(arr[first_valid_idx:])):
                        print(f"{Fore.RED}[ERROR] {name} output {i} has NaN values after initial lookback period{Style.RESET_ALL}")
                        return False
                else:
                    print(f"{Fore.RED}[ERROR] {name} output {i} is all NaN{Style.RESET_ALL}")
                    return False
            
            if inf_count > 0:
                print(f"{Fore.RED}[ERROR] {name} output {i} contains infinite values{Style.RESET_ALL}")
                return False
            
            if name in ["RSI", "MFI", "ULTOSC", "PLUS_DI", "MINUS_DI", "ADX", "DX", "ADXR"]:
                if np.any(arr[~np.isnan(arr)] < 0) or np.any(arr[~np.isnan(arr)] > 100):
                    print(f"{Fore.RED}[ERROR] {name} output {i} values out of range [0, 100]{Style.RESET_ALL}")
                    return False
            elif name == "WILLR":
                if np.any(arr[~np.isnan(arr)] < -100) or np.any(arr[~np.isnan(arr)] > 0):
                    print(f"{Fore.RED}[ERROR] {name} output {i} values out of range [-100, 0]{Style.RESET_ALL}")
                    return False
            elif name in ["CDL2CROWS", "CDL3BLACKCROWS", "CDL3INSIDE", "CDL3LINESTRIKE", "CDL3OUTSIDE", "CDLABANDONEDBABY"]:
                if np.any(~np.isin(arr[~np.isnan(arr)], [-100, 0, 100])):
                    print(f"{Fore.RED}[ERROR] {name} output {i} values not in [-100, 0, 100]{Style.RESET_ALL}")
                    return False
            elif name == "CORREL":
                if np.any(arr[~np.isnan(arr)] < -1) or np.any(arr[~np.isnan(arr)] > 1):
                    print(f"{Fore.RED}[ERROR] {name} output {i} values out of range [-1, 1]{Style.RESET_ALL}")
                    return False
        
        print(f"{Fore.GREEN}[OK] {name} validation passed{Style.RESET_ALL}")
        return True
    except Exception as e:
        print(f"{Fore.RED}[ERROR] Validation for {name} failed: {e}{Style.RESET_ALL}")
        return False

# Validation Function
def validate_indicator_output(name: str, result: any) -> bool:
    """Validate the output of an indicator."""
    print(f"\nValidating {name}...")
    try:
        if isinstance(result, tuple):
            arrays = result
        else:
            arrays = (result,)
        
        for i, arr in enumerate(arrays):
            if not isinstance(arr, np.ndarray):
                print(f"{Fore.RED}[ERROR] {name} output {i} is not a numpy array: {type(arr)}{Style.RESET_ALL}")
                return False
            
            nan_count = np.isnan(arr).sum()
            inf_count = np.isinf(arr).sum()
            print(f"{name} output {i} - NaN count: {nan_count}, Inf count: {inf_count}, Length: {arr.size}")
            
            if nan_count > 0:
                first_valid = np.where(~np.isnan(arr))[0]
                if len(first_valid) > 0:
                    first_valid_idx = first_valid[0]
                    if np.any(np.isnan(arr[first_valid_idx:])):
                        print(f"{Fore.RED}[ERROR] {name} output {i} has NaN values after initial lookback period{Style.RESET_ALL}")
                        return False
                else:
                    print(f"{Fore.RED}[ERROR] {name} output {i} is all NaN{Style.RESET_ALL}")
                    return False
            
            if inf_count > 0:
                print(f"{Fore.RED}[ERROR] {name} output {i} contains infinite values{Style.RESET_ALL}")
                return False
            
            if name in ["RSI", "MFI", "ULTOSC", "PLUS_DI", "MINUS_DI", "ADX", "DX", "ADXR"]:
                if np.any(arr[~np.isnan(arr)] < 0) or np.any(arr[~np.isnan(arr)] > 100):
                    print(f"{Fore.RED}[ERROR] {name} output {i} values out of range [0, 100]{Style.RESET_ALL}")
                    return False
            elif name == "WILLR":
                if np.any(arr[~np.isnan(arr)] < -100) or np.any(arr[~np.isnan(arr)] > 0):
                    print(f"{Fore.RED}[ERROR] {name} output {i} values out of range [-100, 0]{Style.RESET_ALL}")
                    return False
            elif name in ["CDL2CROWS", "CDL3BLACKCROWS", "CDL3INSIDE", "CDL3LINESTRIKE", "CDL3OUTSIDE", "CDLABANDONEDBABY"]:
                if np.any(~np.isin(arr[~np.isnan(arr)], [-100, 0, 100])):
                    print(f"{Fore.RED}[ERROR] {name} output {i} values not in [-100, 0, 100]{Style.RESET_ALL}")
                    return False
            elif name == "CORREL":
                if np.any(arr[~np.isnan(arr)] < -1) or np.any(arr[~np.isnan(arr)] > 1):
                    print(f"{Fore.RED}[ERROR] {name} output {i} values out of range [-1, 1]{Style.RESET_ALL}")
                    return False
        
        print(f"{Fore.GREEN}[OK] {name} validation passed{Style.RESET_ALL}")
        return True
    except Exception as e:
        print(f"{Fore.RED}[ERROR] Validation for {name} failed: {e}{Style.RESET_ALL}")
        return False

# Indicator Functions
def calculate_ema_talib(close: np.ndarray, length: int, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(length, int) or length <= 0:
        raise ValueError("length must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < length:
        raise ValueError(f"close array length ({close.size}) must be at least {length}")
    try:
        ema = talib.EMA(close, timeperiod=length)
        if trim_nans:
            ema = ema[~np.isnan(ema)]
        return ema
    except Exception as e:
        logging.error(f"TA-Lib EMA calculation failed: {e}")
        raise RuntimeError(f"EMA calculation failed: {e}")

def calculate_rsi_talib(close: np.ndarray, length: int, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(length, int) or length < 2:
        raise ValueError("length must be an integer >= 2 for RSI")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < length + 1:
        raise ValueError(f"close array length ({close.size}) must be at least {length + 1} for RSI")
    try:
        rsi = talib.RSI(close, timeperiod=length)
        if trim_nans:
            rsi = rsi[~np.isnan(rsi)]
        return rsi
    except Exception as e:
        logging.error(f"TA-Lib RSI calculation failed: {e}")
        raise RuntimeError(f"RSI calculation failed: {e}")

def calculate_sma_talib(close: np.ndarray, timeperiod: int, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        sma = talib.SMA(close, timeperiod=timeperiod)
        if trim_nans:
            sma = sma[~np.isnan(sma)]
        return sma
    except Exception as e:
        logging.error(f"TA-Lib SMA calculation failed: {e}")
        raise RuntimeError(f"SMA calculation failed: {e}")

def calculate_macd_talib(close: np.ndarray, fastperiod: int = 12, slowperiod: int = 26, signalperiod: int = 9, trim_nans: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Calculate MACD indicator using TA-Lib."""
    logging.debug(f"Calculating MACD with fastperiod={fastperiod}, slowperiod={slowperiod}, signalperiod={signalperiod}, trim_nans={trim_nans}")
    
    if not isinstance(close, np.ndarray) or close.size == 0:
        logging.error("close must be a non-empty numpy array")
        return np.array([]), np.array([]), np.array([])
    
    if not all(isinstance(p, int) and p > 0 for p in [fastperiod, slowperiod, signalperiod]):
        logging.error("periods must be positive integers")
        return np.array([]), np.array([]), np.array([])
    
    if close.size < slowperiod:
        logging.error(f"close array length ({close.size}) must be at least {slowperiod}")
        return np.array([]), np.array([]), np.array([])
    
    try:
        # Replace NaN/infinite values with interpolated values
        close = np.nan_to_num(close, nan=np.nanmean(close), posinf=np.nanmax(close), neginf=np.nanmin(close))
        macd, signal, hist = talib.MACD(close, fastperiod=fastperiod, slowperiod=slowperiod, signalperiod=signalperiod)
        if trim_nans:
            valid = ~np.isnan(macd) & ~np.isnan(signal) & ~np.isnan(hist)
            macd, signal, hist = macd[valid], signal[valid], hist[valid]
        return macd, signal, hist
    except Exception as e:
        logging.error(f"TA-Lib MACD calculation failed with params fastperiod={fastperiod}, slowperiod={slowperiod}, signalperiod={signalperiod}: {e}")
        return np.array([]), np.array([]), np.array([])

def calculate_supertrend(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 10, multiplier: float = 3.0, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("Input arrays must have the same length")
    
    try:
        period = int(period)
        multiplier = float(multiplier)
    except Exception:
        raise ValueError("period must be integer, multiplier must be float")
    
    if period <= 0:
        raise ValueError("period must be a positive integer")
    if multiplier <= 0:
        raise ValueError("multiplier must be a positive number")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")

    try:
        atr = talib.ATR(high, low, close, timeperiod=period)
        hl2 = (high + low) / 2
        upperband = hl2 + multiplier * atr
        lowerband = hl2 - multiplier * atr
        direction = np.where(close > upperband, 1, np.where(close < lowerband, -1, 0))

        if trim_nans:
            direction = direction[~np.isnan(direction)]

        return direction
    except Exception as e:
        logging.error(f"Supertrend calculation failed: {e}")
        raise RuntimeError(f"Supertrend calculation failed: {e}")

def calculate_squeeze_momentum(
    close: np.ndarray,
    high: np.ndarray,
    low: np.ndarray,
    length: int = 20,
    multBB: float = 2.0,
    multKC: float = 1.5,
    trim_nans: bool = False
) -> np.ndarray:
    # Validate inputs
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [close, high, low]):
        raise ValueError("close, high, and low must be non-empty numpy arrays")
    if not all(arr.shape == close.shape for arr in [high, low]):
        raise ValueError("Input arrays must have the same shape")
    if length <= 0 or multBB <= 0 or multKC <= 0:
        raise ValueError("length and multipliers must be positive")
    if close.size < length:
        raise ValueError(f"close array length ({close.size}) must be at least {length}")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [close, high, low]):
        raise ValueError("arrays contain NaN or infinite values")

    try:
        # Fast rolling window using NumPy strides
        def rolling_window(arr, window):
            shape = (arr.size - window + 1, window)
            strides = (arr.strides[0], arr.strides[0])
            return np.lib.stride_tricks.as_strided(arr, shape=shape, strides=strides)

        # Bollinger Bands
        bb_roll = rolling_window(close, length)
        bb_mean = np.mean(bb_roll, axis=1)
        bb_std = np.std(bb_roll, axis=1)
        bb_upper = bb_mean + multBB * bb_std
        bb_lower = bb_mean - multBB * bb_std

        # Keltner Channels (aligned with rolling BB)
        mid = (high + low) / 2
        atr = talib.ATR(high, low, close, timeperiod=length)
        kc_mid = mid[length - 1:]  # offset alignment
        kc_upper = kc_mid + multKC * atr[length - 1:]
        kc_lower = kc_mid - multKC * atr[length - 1:]

        # Detect squeeze
        squeeze = ((bb_upper < kc_upper) & (bb_lower > kc_lower)).astype(int)

        # Calculate momentum
        momentum = close[length:] - close[:-length]

        # Align shape before combining
        min_len = min(len(squeeze), len(momentum))
        raw_momentum = squeeze[:min_len] * momentum[:min_len]

        # Pad result to match full input length
        pad_length = close.size - raw_momentum.size
        squeeze_momentum = np.pad(raw_momentum, (pad_length, 0), constant_values=np.nan)

        if trim_nans:
            squeeze_momentum = squeeze_momentum[~np.isnan(squeeze_momentum)]

        return squeeze_momentum
    except Exception as e:
        logging.error(f"SqueezeMomentum calculation failed: {e}")
        raise RuntimeError(f"SqueezeMomentum calculation failed: {e}")

def calculate_td_sequential(close: np.ndarray, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < 5:
        raise ValueError("close array must have at least 5 elements for TDSequential")

    try:
        td_seq = np.zeros_like(close)
        for i in range(4, len(close)):
            if close[i] > close[i - 4]:
                td_seq[i] = td_seq[i - 1] + 1
            else:
                td_seq[i] = 0
        if trim_nans:
            td_seq = td_seq[~np.isnan(td_seq)]
        return td_seq
    except Exception as e:
        logging.error(f"TDSequential calculation failed: {e}")
        raise RuntimeError(f"TDSequential calculation failed: {e}")

def calculate_rsid(close: np.ndarray, period: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if not isinstance(period, int) or period <= 1:
        raise ValueError("period must be a positive integer greater than 1")
    if close.size < period * 2:
        raise ValueError(f"close array length ({close.size}) must be at least {period * 2} for RSID")

    try:
        rsi = talib.RSI(close, timeperiod=period)
        smoothed = talib.EMA(rsi, timeperiod=period)
        if trim_nans:
            smoothed = smoothed[~np.isnan(smoothed)]
        return smoothed
    except Exception as e:
        logging.error(f"RSID calculation failed: {e}")
        raise RuntimeError(f"RSID calculation failed: {e}")

def calculate_rsik(close: np.ndarray, period: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if not isinstance(period, int) or period <= 1:
        raise ValueError("period must be a positive integer greater than 1")
    if close.size < period + 10:
        raise ValueError(f"close array length ({close.size}) must be at least {period + 10} for RSIK")

    try:
        rsi = talib.RSI(close, timeperiod=period)
        smoothed = talib.KAMA(rsi, timeperiod=10)
        if trim_nans:
            smoothed = smoothed[~np.isnan(smoothed)]
        return smoothed
    except Exception as e:
        logging.error(f"RSIK calculation failed: {e}")
        raise RuntimeError(f"RSIK calculation failed: {e}")

def calculate_ema_cross(close: np.ndarray, fastperiod: int = 12, slowperiod: int = 26, trim_nans: bool = False) -> tuple[np.ndarray, np.ndarray]:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not all(isinstance(p, int) and p > 0 for p in [fastperiod, slowperiod]):
        raise ValueError("fastperiod and slowperiod must be positive integers")
    if fastperiod >= slowperiod:
        raise ValueError("fastperiod must be less than slowperiod")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < slowperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {slowperiod}")
    
    try:
        ema_fast = talib.EMA(close, timeperiod=fastperiod)
        ema_slow = talib.EMA(close, timeperiod=slowperiod)
        
        if trim_nans:
            valid = ~np.isnan(ema_fast) & ~np.isnan(ema_slow)
            ema_fast, ema_slow = ema_fast[valid], ema_slow[valid]
        
        return ema_fast, ema_slow
    except Exception as e:
        logging.error(f"EMA_Cross calculation failed: {e}")
        raise RuntimeError(f"EMA_Cross calculation failed: {e}")

def calculate_price_channel(high: np.ndarray, low: np.ndarray, period: int = 20, trim_nans: bool = False) -> tuple[np.ndarray, np.ndarray]:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low]):
        raise ValueError("high and low must be non-empty numpy arrays")
    if high.size != low.size:
        raise ValueError("high and low arrays must have the same length")
    if not isinstance(period, int) or period <= 0:
        raise ValueError("period must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < period:
        raise ValueError(f"array length ({high.size}) must be at least {period}")

    try:
        upper = talib.MAX(high, timeperiod=period)
        lower = talib.MIN(low, timeperiod=period)
        if trim_nans:
            valid = ~np.isnan(upper) & ~np.isnan(lower)
            upper, lower = upper[valid], lower[valid]
        return upper, lower
    except Exception as e:
        logging.error(f"PriceChannel calculation failed: {e}")
        raise RuntimeError(f"PriceChannel calculation failed: {e}")

def calculate_keltner_channel(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 20, multiplier: float = 2.0, trim_nans: bool = False) -> tuple[np.ndarray, np.ndarray]:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not isinstance(period, int) or period <= 0:
        raise ValueError("period must be a positive integer")
    if not isinstance(multiplier, (int, float)) or multiplier <= 0:
        raise ValueError("multiplier must be a positive number")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < period:
        raise ValueError(f"array length ({high.size}) must be at least {period}")

    try:
        ema = talib.EMA(close, timeperiod=period)
        atr = talib.ATR(high, low, close, timeperiod=period)
        upper = ema + (multiplier * atr)
        lower = ema - (multiplier * atr)
        if trim_nans:
            valid = ~np.isnan(upper) & ~np.isnan(lower)
            upper, lower = upper[valid], lower[valid]
        return upper, lower
    except Exception as e:
        logging.error(f"KeltnerChannel calculation failed: {e}")
        raise RuntimeError(f"KeltnerChannel calculation failed: {e}")

def calculate_momentum_slope(close: np.ndarray, period: int = 10, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(period, int) or period <= 0:
        raise ValueError("period must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < period:
        raise ValueError(f"close array length ({close.size}) must be at least {period}")

    try:
        mom = talib.MOM(close, timeperiod=period)
        slope = np.gradient(mom)
        if trim_nans:
            slope = slope[~np.isnan(slope)]
        return slope
    except Exception as e:
        logging.error(f"MomentumSlope calculation failed: {e}")
        raise RuntimeError(f"MomentumSlope calculation failed: {e}")

def calculate_breakout_confirmation(close: np.ndarray, high: np.ndarray, low: np.ndarray, period: int = 20, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [close, high, low]):
        raise ValueError("close, high, and low must be non-empty numpy arrays")
    if not all(arr.size == close.size for arr in [high, low]):
        raise ValueError("All input arrays must have the same length")
    if not isinstance(period, int) or period <= 0:
        raise ValueError("period must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [close, high, low]):
        raise ValueError("arrays contain NaN or infinite values")
    if close.size < period:
        raise ValueError(f"close array length ({close.size}) must be at least {period}")

    try:
        upper = talib.MAX(high, timeperiod=period)
        lower = talib.MIN(low, timeperiod=period)
        breakout = np.where(close > upper, 1, np.where(close < lower, -1, 0))
        if trim_nans:
            breakout = breakout[~np.isnan(breakout)]
        return breakout
    except Exception as e:
        logging.error(f"BreakoutConfirmation calculation failed: {e}")
        raise RuntimeError(f"BreakoutConfirmation calculation failed: {e}")

def calculate_bbands_talib(close: np.ndarray, timeperiod: int = 20, nbdevup: float = 2.0, nbdevdn: float = 2.0, trim_nans: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    # Safely coerce timeperiod to int
    try:
        timeperiod = int(round(timeperiod))
    except Exception:
        raise ValueError("timeperiod must be coercible to a positive integer")

    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if not all(isinstance(n, (int, float)) and n > 0 for n in [nbdevup, nbdevdn]):
        raise ValueError("nbdevup and nbdevdn must be positive numbers")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        upper, middle, lower = talib.BBANDS(close, timeperiod=timeperiod, nbdevup=nbdevup, nbdevdn=nbdevdn)
        if trim_nans:
            valid = ~np.isnan(upper) & ~np.isnan(middle) & ~np.isnan(lower)
            upper, middle, lower = upper[valid], middle[valid], lower[valid]
        return upper, middle, lower
    except Exception as e:
        logging.error(f"TA-Lib BBANDS calculation failed: {e}")
        raise RuntimeError(f"BBANDS calculation failed: {e}")

def calculate_atr_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        atr = talib.ATR(high, low, close, timeperiod=timeperiod)
        if trim_nans:
            atr = atr[~np.isnan(atr)]
        return atr
    except Exception as e:
        logging.error(f"TA-Lib ATR calculation failed: {e}")
        raise RuntimeError(f"ATR calculation failed: {e}")

def calculate_stoch_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, fastk_period: int = 14, slowk_period: int = 3, slowd_period: int = 3, trim_nans: bool = False) -> tuple[np.ndarray, np.ndarray]:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not all(isinstance(p, int) and p > 0 for p in [fastk_period, slowk_period, slowd_period]):
        raise ValueError("periods must be positive integers")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < fastk_period:
        raise ValueError(f"array length ({high.size}) must be at least {fastk_period}")
    try:
        slowk, slowd = talib.STOCH(high, low, close, fastk_period=fastk_period, slowk_period=slowk_period, slowd_period=slowd_period)
        if trim_nans:
            valid = ~np.isnan(slowk) & ~np.isnan(slowd)
            slowk, slowd = slowk[valid], slowd[valid]
        return slowk, slowd
    except Exception as e:
        logging.error(f"TA-Lib STOCH calculation failed: {e}")
        raise RuntimeError(f"STOCH calculation fails: {e}")

def calculate_cci_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        cci = talib.CCI(high, low, close, timeperiod=timeperiod)
        if trim_nans:
            cci = cci[~np.isnan(cci)]
        return cci
    except Exception as e:
        logging.error(f"TA-Lib CCI calculation failed: {e}")
        raise RuntimeError(f"CCI calculation failed: {e}")

def calculate_obv_talib(close: np.ndarray, volume: np.ndarray, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [close, volume]):
        raise ValueError("close and volume must be non-empty numpy arrays")
    if close.size != volume.size:
        raise ValueError("close and volume arrays must have the same length")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [close, volume]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        obv = talib.OBV(close, volume)
        if trim_nans:
            obv = obv[~np.isnan(obv)]
        return obv
    except Exception as e:
        logging.error(f"TA-Lib OBV calculation failed: {e}")
        raise RuntimeError(f"OBV calculation failed: {e}")

def calculate_adx_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        adx = talib.ADX(high, low, close, timeperiod=timeperiod)
        if trim_nans:
            adx = adx[~np.isnan(adx)]
        return adx
    except Exception as e:
        logging.error(f"TA-Lib ADX calculation failed: {e}")
        raise RuntimeError(f"ADX calculation failed: {e}")

def calculate_roc_talib(close: np.ndarray, timeperiod: int = 10, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        roc = talib.ROC(close, timeperiod=timeperiod)
        if trim_nans:
            roc = roc[~np.isnan(roc)]
        return roc
    except Exception as e:
        logging.error(f"TA-Lib ROC calculation failed: {e}")
        raise RuntimeError(f"ROC calculation failed: {e}")

def calculate_willr_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        willr = talib.WILLR(high, low, close, timeperiod=timeperiod)
        if trim_nans:
            willr = willr[~np.isnan(willr)]
        return willr
    except Exception as e:
        logging.error(f"TA-Lib WILLR calculation failed: {e}")
        raise RuntimeError(f"WILLR calculation failed: {e}")

def calculate_ultosc_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, timeperiod1: int = 7, timeperiod2: int = 14, timeperiod3: int = 28, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not all(isinstance(p, int) and p > 0 for p in [timeperiod1, timeperiod2, timeperiod3]):
        raise ValueError("timeperiods must be positive integers")
    if timeperiod1 >= timeperiod2 or timeperiod2 >= timeperiod3:
        raise ValueError("timeperiod1 < timeperiod2 < timeperiod3 must hold")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod3:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod3}")
    try:
        ultosc = talib.ULTOSC(high, low, close, timeperiod1=timeperiod1, timeperiod2=timeperiod2, timeperiod3=timeperiod3)
        if trim_nans:
            ultosc = ultosc[~np.isnan(ultosc)]
        return ultosc
    except Exception as e:
        logging.error(f"TA-Lib ULTOSC calculation failed: {e}")
        raise RuntimeError(f"ULTOSC calculation failed: {e}")

def calculate_stddev_talib(close: np.ndarray, timeperiod: int = 5, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        stddev = talib.STDDEV(close, timeperiod=timeperiod)
        if trim_nans:
            stddev = stddev[~np.isnan(stddev)]
        return stddev
    except Exception as e:
        logging.error(f"TA-Lib STDDEV calculation failed: {e}")
        raise RuntimeError(f"STDDEV calculation failed: {e}")

def calculate_trange_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        trange = talib.TRANGE(high, low, close)
        if trim_nans:
            trange = trange[~np.isnan(trange)]
        return trange
    except Exception as e:
        logging.error(f"TA-Lib TRANGE calculation failed: {e}")
        raise RuntimeError(f"TRANGE calculation failed: {e}")

def calculate_ad_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close, volume]):
        raise ValueError("high, low, close, and volume must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close, volume]):
        raise ValueError("all arrays must have the same length")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close, volume]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        ad = talib.AD(high, low, close, volume)
        if trim_nans:
            ad = ad[~np.isnan(ad)]
        return ad
    except Exception as e:
        logging.error(f"TA-Lib AD calculation failed: {e}")
        raise RuntimeError(f"AD calculation failed: {e}")

def calculate_adosc_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray, fastperiod: int = 3, slowperiod: int = 10, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close, volume]):
        raise ValueError("high, low, close, and volume must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close, volume]):
        raise ValueError("all arrays must have the same length")
    if not all(isinstance(p, int) and p > 0 for p in [fastperiod, slowperiod]):
        raise ValueError("periods must be positive integers")
    if fastperiod >= slowperiod:
        raise ValueError("fastperiod must be less than slowperiod")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close, volume]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < slowperiod:
        raise ValueError(f"array length ({high.size}) must be at least {slowperiod}")
    try:
        adosc = talib.ADOSC(high, low, close, volume, fastperiod=fastperiod, slowperiod=slowperiod)
        if trim_nans:
            adosc = adosc[~np.isnan(adosc)]
        return adosc
    except Exception as e:
        logging.error(f"TA-Lib ADOSC calculation failed: {e}")
        raise RuntimeError(f"ADOSC calculation failed: {e}")

def calculate_sar_talib(high: np.ndarray, low: np.ndarray, acceleration: float = 0.02, maximum: float = 0.2, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low]):
        raise ValueError("high and low must be non-empty numpy arrays")
    if high.size != low.size:
        raise ValueError("high and low arrays must have the same length")
    if not all(isinstance(p, (int, float)) and p > 0 for p in [acceleration, maximum]):
        raise ValueError("acceleration and maximum must be positive numbers")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        sar = talib.SAR(high, low, acceleration=acceleration, maximum=maximum)
        if trim_nans:
            sar = sar[~np.isnan(sar)]
        return sar
    except Exception as e:
        logging.error(f"TA-Lib SAR calculation failed: {e}")
        raise RuntimeError(f"SAR calculation failed: {e}")

def calculate_stochrsi_talib(close: np.ndarray, timeperiod: int = 14, fastk_period: int = 5, fastd_period: int = 3, trim_nans: bool = False) -> tuple[np.ndarray, np.ndarray]:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not all(isinstance(p, int) and p > 0 for p in [timeperiod, fastk_period, fastd_period]):
        raise ValueError("periods must be positive integers")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod + fastk_period:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod + fastk_period}")
    try:
        fastk, fastd = talib.STOCHRSI(close, timeperiod=timeperiod, fastk_period=fastk_period, fastd_period=fastd_period)
        if trim_nans:
            valid = ~np.isnan(fastk) & ~np.isnan(fastd)
            fastk, fastd = fastk[valid], fastd[valid]
        return fastk, fastd
    except Exception as e:
        logging.error(f"TA-Lib STOCHRSI calculation failed: {e}")
        raise RuntimeError(f"STOCHRSI calculation failed: {e}")

def calculate_cmo_talib(close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        cmo = talib.CMO(close, timeperiod=timeperiod)
        if trim_nans:
            cmo = cmo[~np.isnan(cmo)]
        return cmo
    except Exception as e:
        logging.error(f"TA-Lib CMO calculation failed: {e}")
        raise RuntimeError(f"CMO calculation failed: {e}")

def calculate_mfi_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close, volume]):
        raise ValueError("high, low, close, and volume must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close, volume]):
        raise ValueError("all arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close, volume]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        mfi = talib.MFI(high, low, close, volume, timeperiod=timeperiod)
        if trim_nans:
            mfi = mfi[~np.isnan(mfi)]
        return mfi
    except Exception as e:
        logging.error(f"TA-Lib MFI calculation failed: {e}")
        raise RuntimeError(f"MFI calculation failed: {e}")

def calculate_dx_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        dx = talib.DX(high, low, close, timeperiod=timeperiod)
        if trim_nans:
            dx = dx[~np.isnan(dx)]
        return dx
    except Exception as e:
        logging.error(f"TA-Lib DX calculation failed: {e}")
        raise RuntimeError(f"DX calculation failed: {e}")

def calculate_trix_talib(close: np.ndarray, timeperiod: int = 15, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod * 3:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod * 3}")
    try:
        trix = talib.TRIX(close, timeperiod=timeperiod)
        if trim_nans:
            trix = trix[~np.isnan(trix)]
        return trix
    except Exception as e:
        logging.error(f"TA-Lib TRIX calculation failed: {e}")
        raise RuntimeError(f"TRIX calculation failed: {e}")

def calculate_apo_talib(close: np.ndarray, fastperiod: int = 12, slowperiod: int = 26, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not all(isinstance(p, int) and p > 0 for p in [fastperiod, slowperiod]):
        raise ValueError("periods must be positive integers")
    if fastperiod >= slowperiod:
        raise ValueError("fastperiod must be less than slowperiod")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < slowperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {slowperiod}")
    try:
        apo = talib.APO(close, fastperiod=fastperiod, slowperiod=slowperiod)
        if trim_nans:
            apo = apo[~np.isnan(apo)]
        return apo
    except Exception as e:
        logging.error(f"TA-Lib APO calculation failed: {e}")
        raise RuntimeError(f"APO calculation failed: {e}")

def calculate_ppo_talib(close: np.ndarray, fastperiod: int = 12, slowperiod: int = 26, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not all(isinstance(p, int) and p > 0 for p in [fastperiod, slowperiod]):
        raise ValueError("periods must be positive integers")
    if fastperiod >= slowperiod:
        raise ValueError("fastperiod must be less than slowperiod")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < slowperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {slowperiod}")
    try:
        ppo = talib.PPO(close, fastperiod=fastperiod, slowperiod=slowperiod)
        if trim_nans:
            ppo = ppo[~np.isnan(ppo)]
        return ppo
    except Exception as e:
        logging.error(f"TA-Lib PPO calculation failed: {e}")
        raise RuntimeError(f"PPO calculation failed: {e}")

def calculate_aroon_talib(high: np.ndarray, low: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> tuple[np.ndarray, np.ndarray]:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low]):
        raise ValueError("high and low must be non-empty numpy arrays")
    if high.size != low.size:
        raise ValueError("high and low arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        aroon_down, aroon_up = talib.AROON(high, low, timeperiod=timeperiod)
        if trim_nans:
            valid = ~np.isnan(aroon_down) & ~np.isnan(aroon_up)
            aroon_down, aroon_up = aroon_down[valid], aroon_up[valid]
        return aroon_down, aroon_up
    except Exception as e:
        logging.error(f"TA-Lib AROON calculation failed: {e}")
        raise RuntimeError(f"AROON calculation failed: {e}")

def calculate_bop_talib(open: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [open, high, low, close]):
        raise ValueError("open, high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == open.size for arr in [high, low, close]):
        raise ValueError("all arrays must have the same length")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [open, high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        bop = talib.BOP(open, high, low, close)
        if trim_nans:
            bop = bop[~np.isnan(bop)]
        return bop
    except Exception as e:
        logging.error(f"TA-Lib BOP calculation failed: {e}")
        raise RuntimeError(f"BOP calculation failed: {e}")

def calculate_kama_talib(close: np.ndarray, timeperiod: int = 10, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        kama = talib.KAMA(close, timeperiod=timeperiod)
        if trim_nans:
            kama = kama[~np.isnan(kama)]
        return kama
    except Exception as e:
        logging.error(f"TA-Lib KAMA calculation failed: {e}")
        raise RuntimeError(f"KAMA calculation failed: {e}")

def calculate_tema_talib(close: np.ndarray, timeperiod: int = 10, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod * 3:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod * 3}")
    try:
        tema = talib.TEMA(close, timeperiod=timeperiod)
        if trim_nans:
            tema = tema[~np.isnan(tema)]
        return tema
    except Exception as e:
        logging.error(f"TA-Lib TEMA calculation failed: {e}")
        raise RuntimeError(f"TEMA calculation failed: {e}")

def calculate_natr_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        natr = talib.NATR(high, low, close, timeperiod=timeperiod)
        if trim_nans:
            natr = natr[~np.isnan(natr)]
        return natr
    except Exception as e:
        logging.error(f"TA-Lib NATR calculation failed: {e}")
        raise RuntimeError(f"NATR calculation failed: {e}")

def calculate_mom_talib(close: np.ndarray, timeperiod: int = 10, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        mom = talib.MOM(close, timeperiod=timeperiod)
        if trim_nans:
            mom = mom[~np.isnan(mom)]
        return mom
    except Exception as e:
        logging.error(f"TA-Lib MOM calculation failed: {e}")
        raise RuntimeError(f"MOM calculation failed: {e}")

def calculate_rocr_talib(close: np.ndarray, timeperiod: int = 10, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        rocr = talib.ROCR(close, timeperiod=timeperiod)
        if trim_nans:
            rocr = rocr[~np.isnan(rocr)]
        return rocr
    except Exception as e:
        logging.error(f"TA-Lib ROCR calculation failed: {e}")
        raise RuntimeError(f"ROCR calculation failed: {e}")

def calculate_rocp_talib(close: np.ndarray, timeperiod: int = 10, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        rocp = talib.ROCP(close, timeperiod=timeperiod)
        if trim_nans:
            rocp = rocp[~np.isnan(rocp)]
        return rocp
    except Exception as e:
        logging.error(f"TA-Lib ROCP calculation failed: {e}")
        raise RuntimeError(f"ROCP calculation failed: {e}")

def calculate_plus_di_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        plus_di = talib.PLUS_DI(high, low, close, timeperiod=timeperiod)
        if trim_nans:
            plus_di = plus_di[~np.isnan(plus_di)]
        return plus_di
    except Exception as e:
        logging.error(f"TA-Lib PLUS_DI calculation failed: {e}")
        raise RuntimeError(f"PLUS_DI calculation failed: {e}")

def calculate_minus_di_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        adx = talib.ADX(high, low, close, timeperiod=timeperiod)
        if trim_nans:
            adx = adx[~np.isnan(adx)]
        return adx
    except Exception as e:
        logging.error(f"TA-Lib ADXR calculation failed: {e}")
        raise RuntimeError(f"ADXR calculation failed: {e}")

def calculate_dema_talib(close: np.ndarray, timeperiod: int = 10, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod * 2:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod * 2}")
    try:
        dema = talib.DEMA(close, timeperiod=timeperiod)
        if trim_nans:
            dema = dema[~np.isnan(dema)]
        return dema
    except Exception as e:
        logging.error(f"TA-Lib DEMA calculation failed: {e}")
        raise RuntimeError(f"DEMA calculation failed: {e}")

def calculate_trima_talib(close: np.ndarray, timeperiod: int = 10, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        trima = talib.TRIMA(close, timeperiod=timeperiod)
        if trim_nans:
            trima = trima[~np.isnan(trima)]
        return trima
    except Exception as e:
        logging.error(f"TA-Lib TRIMA calculation failed: {e}")
        raise RuntimeError(f"TRIMA calculation failed: {e}")

def calculate_linearreg_talib(close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        linearreg = talib.LINEARREG(close, timeperiod=timeperiod)
        if trim_nans:
            linearreg = linearreg[~np.isnan(linearreg)]
        return linearreg
    except Exception as e:
        logging.error(f"TA-Lib LINEARREG calculation failed: {e}")
        raise RuntimeError(f"LINEARREG calculation failed: {e}")

def calculate_linearreg_slope_talib(close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        slope = talib.LINEARREG_SLOPE(close, timeperiod=timeperiod)
        if trim_nans:
            slope = slope[~np.isnan(slope)]
        return slope
    except Exception as e:
        logging.error(f"TA-Lib LINEARREG_SLOPE calculation failed: {e}")
        raise RuntimeError(f"LINEARREG_SLOPE calculation failed: {e}")

def calculate_tsf_talib(close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        tsf = talib.TSF(close, timeperiod=timeperiod)
        if trim_nans:
            tsf = tsf[~np.isnan(tsf)]
        return tsf
    except Exception as e:
        logging.error(f"TA-Lib TSF calculation failed: {e}")
        raise RuntimeError(f"TSF calculation failed: {e}")

def calculate_var_talib(close: np.ndarray, timeperiod: int = 5, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")
    try:
        var = talib.VAR(close, timeperiod=timeperiod)
        if trim_nans:
            var = var[~np.isnan(var)]
        return var
    except Exception as e:
        logging.error(f"TA-Lib VAR calculation failed: {e}")
        raise RuntimeError(f"VAR calculation failed: {e}")

def calculate_beta_talib(high: np.ndarray, close: np.ndarray, timeperiod: int = 5, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, close]):
        raise ValueError("high and close must be non-empty numpy arrays")
    if high.size != close.size:
        raise ValueError("high and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        beta = talib.BETA(high, close, timeperiod=timeperiod)
        if trim_nans:
            beta = beta[~np.isnan(beta)]
        return beta
    except Exception as e:
        logging.error(f"TA-Lib BETA calculation failed: {e}")
        raise RuntimeError(f"BETA calculation failed: {e}")

def calculate_correl_talib(high: np.ndarray, close: np.ndarray, timeperiod: int = 30, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, close]):
        raise ValueError("high and close must be non-empty numpy arrays")
    if high.size != close.size:
        raise ValueError("high and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, close]):
        raise ValueError("arrays contain NaN or infinite values")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    try:
        correl = talib.CORREL(high, close, timeperiod=timeperiod)
        if trim_nans:
            correl = correl[~np.isnan(correl)]
        return correl
    except Exception as e:
        logging.error(f"TA-Lib CORREL calculation failed: {e}")
        raise RuntimeError(f"CORREL calculation failed: {e}")

def calculate_cdl2crows_talib(open: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [open, high, low, close]):
        raise ValueError("open, high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == open.size for arr in [high, low, close]):
        raise ValueError("all arrays must have the same length")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [open, high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        cdl2crows = talib.CDL2CROWS(open, high, low, close)
        if trim_nans:
            cdl2crows = cdl2crows[~np.isnan(cdl2crows)]
        return cdl2crows
    except Exception as e:
        logging.error(f"TA-Lib CDL2CROWS calculation failed: {e}")
        raise RuntimeError(f"CDL2CROWS calculation failed: {e}")

def calculate_cdl3blackcrows_talib(open: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [open, high, low, close]):
        raise ValueError("open, high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == open.size for arr in [high, low, close]):
        raise ValueError("all arrays must have the same length")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [open, high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        cdl3blackcrows = talib.CDL3BLACKCROWS(open, high, low, close)
        if trim_nans:
            cdl3blackcrows = cdl3blackcrows[~np.isnan(cdl3blackcrows)]
        return cdl3blackcrows
    except Exception as e:
        logging.error(f"TA-Lib CDL3BLACKCROWS calculation failed: {e}")
        raise RuntimeError(f"CDL3BLACKCROWS calculation failed: {e}")

def calculate_cdl3inside_talib(open: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [open, high, low, close]):
        raise ValueError("open, high, and close must be non-empty numpy arrays")
    if not all(arr.size == open.size for arr in [high, low, close]):
        raise ValueError("all arrays must have the same length")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [open, high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        cdl3inside = talib.CDL3INSIDE(open, high, low, close)
        if trim_nans:
            cdl3inside = cdl3inside[~np.isnan(cdl3inside)]
        return cdl3inside
    except Exception as e:
        logging.error(f"TA-Lib CDL3INSIDE calculation failed: {e}")
        raise RuntimeError(f"CDL3INSIDE calculation failed: {e}")

def calculate_cdl3linestrike_talib(open: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [open, high, low, close]):
        raise ValueError("open, high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == open.size for arr in [high, low, close]):
        raise ValueError("all arrays must have the same length")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [open, high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        cdl3linestrike = talib.CDL3LINESTRIKE(open, high, low, close)
        if trim_nans:
            cdl3linestrike = cdl3linestrike[~np.isnan(cdl3linestrike)]
        return cdl3linestrike
    except Exception as e:
        logging.error(f"TA-Lib CDL3LINESTRIKE calculation failed: {e}")
        raise RuntimeError(f"CDL3LINESTRIKE calculation failed: {e}")

def calculate_cdl3outside_talib(open: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [open, high, low, close]):
        raise ValueError("open, high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == open.size for arr in [high, low, close]):
        raise ValueError("all arrays must have the same length")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [open, high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        cdl3outside = talib.CDL3OUTSIDE(open, high, low, close)
        if trim_nans:
            cdl3outside = cdl3outside[~np.isnan(cdl3outside)]
        return cdl3outside
    except Exception as e:
        logging.error(f"TA-Lib CDL3OUTSIDE calculation failed: {e}")
        raise RuntimeError(f"CDL3OUTSIDE calculation failed: {e}")

def calculate_cdlabandonedbaby_talib(open: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray, penetration: float = 0.3, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [open, high, low, close]):
        raise ValueError("open, high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == open.size for arr in [high, low, close]):
        raise ValueError("all arrays must have the same length")
    if not isinstance(penetration, (int, float)) or penetration < 0:
        raise ValueError("penetration must be a non-negative number")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [open, high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        cdlabandonedbaby = talib.CDLABANDONEDBABY(open, high, low, close, penetration=penetration)
        if trim_nans:
            cdlabandonedbaby = cdlabandonedbaby[~np.isnan(cdlabandonedbaby)]
        return cdlabandonedbaby
    except Exception as e:
        logging.error(f"TA-Lib CDLABANDONEDBABY calculation failed: {e}")
        raise RuntimeError(f"CDLABANDONEDBABY calculation failed: {e}")
    

def calculate_cdl_doji_talib(open: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [open, high, low, close]):
        raise ValueError("open, high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == open.size for arr in [high, low, close]):
        raise ValueError("all arrays must have the same length")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [open, high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        cdldoji = talib.CDLDOJI(open, high, low, close)
        if trim_nans:
            cdldoji = cdldoji[~np.isnan(cdldoji)]
        return cdldoji
    except Exception as e:
        logging.error(f"TA-Lib CDLDOJI calculation failed: {e}")
        raise RuntimeError(f"CDLDOJI calculation failed: {e}")
    
def calculate_vpci(close: np.ndarray, volume: np.ndarray, short_period: int = 5, long_period: int = 20, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [close, volume]):
        raise ValueError("close and volume must be non-empty numpy arrays")
    if close.size != volume.size:
        raise ValueError("close and volume arrays must have the same length")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)) or np.any(np.isnan(volume)) or np.any(np.isinf(volume)):
        raise ValueError("arrays contain NaN or infinite values")
    if not isinstance(short_period, int) or not isinstance(long_period, int):
        raise ValueError("short_period and long_period must be integers")
    if short_period <= 0 or long_period <= 0:
        raise ValueError("periods must be positive integers")
    if close.size < max(short_period, long_period):
        raise ValueError("input arrays must be longer than the longest period")

    try:
        vpc = talib.EMA(volume * close, timeperiod=short_period)
        vpr = talib.EMA(volume, timeperiod=short_period)
        price_ema = talib.EMA(close, timeperiod=long_period)
        vpci = (vpc / vpr) / price_ema

        if trim_nans:
            vpci = vpci[~np.isnan(vpci)]
        return vpci
    except Exception as e:
        logging.error(f"VPCI calculation failed: {e}")
        raise RuntimeError(f"VPCI calculation failed: {e}")

def calculate_adxr_talib(high: np.ndarray, low: np.ndarray, close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")
    try:
        adxr = talib.ADXR(high, low, close, timeperiod=timeperiod)
        if trim_nans:
            adxr = adxr[~np.isnan(adxr)]
        return adxr
    except Exception as e:
        logging.error(f"TA-Lib ADXR calculation failed: {e}")
        raise RuntimeError(f"ADXR calculation failed: {e}")

def calculate_atr_percent(high: np.ndarray, low: np.ndarray, close: np.ndarray, timeperiod: int = 14, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if high.size < timeperiod:
        raise ValueError(f"array length ({high.size}) must be at least {timeperiod}")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")

    try:
        atr = talib.ATR(high, low, close, timeperiod=timeperiod)
        atr_percent = atr / close * 100
        if trim_nans:
            atr_percent = atr_percent[~np.isnan(atr_percent)]
        return atr_percent
    except Exception as e:
        logging.error(f"ATRPercent calculation failed: {e}")
        raise RuntimeError(f"ATRPercent calculation failed: {e}")

def calculate_ma(close: np.ndarray, timeperiod: int = 14, method: str = "SMA", trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if method not in ["SMA", "EMA"]:
        raise ValueError("method must be 'SMA' or 'EMA'")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")
    if close.size < timeperiod:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod}")

    try:
        if method == "EMA":
            ma = talib.EMA(close, timeperiod=timeperiod)
        else:
            ma = talib.SMA(close, timeperiod=timeperiod)

        if trim_nans:
            ma = ma[~np.isnan(ma)]
        return ma
    except Exception as e:
        logging.error(f"TA-Lib {method} calculation failed: {e}")
        raise RuntimeError(f"{method} calculation failed: {e}")

def calculate_roc_threshold(
    close: np.ndarray,
    threshold: float = 0.01,
    timeperiod: int = 10,
    trim_nans: bool = False
) -> np.ndarray:
    """
    ROC Threshold Signal: returns +1 if ROC > threshold, -1 if ROC < -threshold, else 0.
    """
    # --- Input Validation ---
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(threshold, (int, float)):
        raise ValueError("threshold must be a float or int")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if close.size < timeperiod + 1:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod + 1}")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")

    # --- ROC Calculation + Classification ---
    try:
        roc = talib.ROC(close, timeperiod=timeperiod)
        signal = np.where(roc > threshold, 1, np.where(roc < -threshold, -1, 0))
        if trim_nans:
            signal = signal[~np.isnan(signal)]
        return signal
    except Exception as e:
        logging.error(f"ROC_Threshold calculation failed: {e}")
        raise RuntimeError(f"ROC_Threshold calculation failed: {e}")

def calculate_rsi_threshold(close: np.ndarray, timeperiod: int = 14, overbought: float = 70, oversold: float = 30, trim_nans: bool = False) -> np.ndarray:
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")
    if not isinstance(timeperiod, int) or timeperiod <= 0:
        raise ValueError("timeperiod must be a positive integer")
    if not isinstance(overbought, (int, float)) or not isinstance(oversold, (int, float)):
        raise ValueError("overbought and oversold must be numbers")
    if not (0 < oversold < overbought < 100):
        raise ValueError("thresholds must satisfy 0 < oversold < overbought < 100")
    if close.size < timeperiod + 1:
        raise ValueError(f"close array length ({close.size}) must be at least {timeperiod + 1}")
    if np.any(np.isnan(close)) or np.any(np.isinf(close)):
        raise ValueError("close array contains NaN or infinite values")

    try:
        rsi = talib.RSI(close, timeperiod=timeperiod)
        signal = np.where(rsi > overbought, -1, np.where(rsi < oversold, 1, 0))
        if trim_nans:
            signal = signal[~np.isnan(signal)]
        return signal
    except Exception as e:
        logging.error(f"RSI_Threshold calculation failed: {e}")
        raise RuntimeError(f"RSI_Threshold calculation failed: {e}")

def calculate_stochastic_momentum(high: np.ndarray, low: np.ndarray, close: np.ndarray, fastk_period: int = 14, slowk_period: int = 3, slowd_period: int = 3, trim_nans: bool = False) -> np.ndarray:
    if not all(isinstance(arr, np.ndarray) and arr.size > 0 for arr in [high, low, close]):
        raise ValueError("high, low, and close must be non-empty numpy arrays")
    if not all(arr.size == high.size for arr in [low, close]):
        raise ValueError("high, low, and close arrays must have the same length")
    if not all(isinstance(p, int) and p > 0 for p in [fastk_period, slowk_period, slowd_period]):
        raise ValueError("periods must be positive integers")
    if high.size < fastk_period:
        raise ValueError(f"array length ({high.size}) must be at least {fastk_period}")
    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [high, low, close]):
        raise ValueError("arrays contain NaN or infinite values")

    try:
        fastk, fastd = talib.STOCH(high, low, close, fastk_period=fastk_period, slowk_period=slowk_period, slowd_period=slowd_period)
        signal = np.where(fastk > fastd, 1, np.where(fastk < fastd, -1, 0))
        if trim_nans:
            signal = signal[~np.isnan(signal)]
        return signal
    except Exception as e:
        logging.error(f"StochasticMomentum calculation failed: {e}")
        raise RuntimeError(f"StochasticMomentum calculation failed: {e}")

def calculate_rsi_kaufman(close: np.ndarray, kama_period: int = 10, rsi_period: int = 14, trim_nans: bool = False) -> np.ndarray:
    """
    Calculate Kaufman-smoothed RSI (RSIK) using TA-Lib.
    KAMA is applied to the close prices, and RSI is calculated from the smoothed series.
    """
    if not isinstance(close, np.ndarray) or close.size == 0:
        raise ValueError("close must be a non-empty numpy array")

    if any(np.any(np.isnan(arr)) or np.any(np.isinf(arr)) for arr in [close]):
        raise ValueError("close array contains NaN or infinite values")

    if not isinstance(kama_period, int) or kama_period <= 0:
        raise ValueError("kama_period must be a positive integer")
    
    if not isinstance(rsi_period, int) or rsi_period < 2:
        raise ValueError("rsi_period must be an integer >= 2")
    
    if close.size < max(kama_period, rsi_period) + 1:
        raise ValueError(f"close array length ({close.size}) must be at least {max(kama_period, rsi_period) + 1} for RSIK")

    try:
        kama = talib.KAMA(close, timeperiod=kama_period)
        rsik = talib.RSI(kama, timeperiod=rsi_period)

        if trim_nans:
            rsik = rsik[~np.isnan(rsik)]

        return rsik
    except Exception as e:
        logging.error(f"RSIK (RSI + Kaufman) calculation failed: {e}")
        raise RuntimeError(f"RSIK calculation failed: {e}")


# Indicator Function and Column Mappings
INDICATOR_FUNCTIONS = {
    "calculate_ema_talib": calculate_ema_talib,
    "calculate_rsi_talib": calculate_rsi_talib,
    "calculate_sma_talib": calculate_sma_talib,
    "calculate_macd_talib": calculate_macd_talib,
    "calculate_bbands_talib": calculate_bbands_talib,
    "calculate_atr_talib": calculate_atr_talib,
    "calculate_stoch_talib": calculate_stoch_talib,
    "calculate_cci_talib": calculate_cci_talib,
    "calculate_obv_talib": calculate_obv_talib,
    "calculate_adx_talib": calculate_adx_talib,
    "calculate_roc_talib": calculate_roc_talib,
    "calculate_willr_talib": calculate_willr_talib,
    "calculate_ultosc_talib": calculate_ultosc_talib,
    "calculate_stddev_talib": calculate_stddev_talib,
    "calculate_trange_talib": calculate_trange_talib,
    "calculate_ad_talib": calculate_ad_talib,
    "calculate_adosc_talib": calculate_adosc_talib,
    "calculate_sar_talib": calculate_sar_talib,
    "calculate_stochrsi_talib": calculate_stochrsi_talib,
    "calculate_cmo_talib": calculate_cmo_talib,
    "calculate_mfi_talib": calculate_mfi_talib,
    "calculate_dx_talib": calculate_dx_talib,
    "calculate_trix_talib": calculate_trix_talib,
    "calculate_apo_talib": calculate_apo_talib,
    "calculate_ppo_talib": calculate_ppo_talib,
    "calculate_aroon_talib": calculate_aroon_talib,
    "calculate_bop_talib": calculate_bop_talib,
    "calculate_kama_talib": calculate_kama_talib,
    "calculate_tema_talib": calculate_tema_talib,
    "calculate_natr_talib": calculate_natr_talib,
    "calculate_mom_talib": calculate_mom_talib,
    "calculate_rocr_talib": calculate_rocr_talib,
    "calculate_rocp_talib": calculate_rocp_talib,
    "calculate_plus_di_talib": calculate_plus_di_talib,
    "calculate_minus_di_talib": calculate_minus_di_talib,
    "calculate_dema_talib": calculate_dema_talib,
    "calculate_trima_talib": calculate_trima_talib,
    "calculate_linearreg_talib": calculate_linearreg_talib,
    "calculate_linearreg_slope_talib": calculate_linearreg_slope_talib,
    "calculate_tsf_talib": calculate_tsf_talib,
    "calculate_var_talib": calculate_var_talib,
    "calculate_beta_talib": calculate_beta_talib,
    "calculate_correl_talib": calculate_correl_talib,
    "calculate_cdl2crows_talib": calculate_cdl2crows_talib,
    "calculate_cdl3blackcrows_talib": calculate_cdl3blackcrows_talib,
    "calculate_cdl3inside_talib": calculate_cdl3inside_talib,
    "calculate_cdl3linestrike_talib": calculate_cdl3linestrike_talib,
    "calculate_cdl3outside_talib": calculate_cdl3outside_talib,
    "calculate_cdlabandonedbaby_talib": calculate_cdlabandonedbaby_talib,
    "calculate_cdl_doji_talib": calculate_cdl_doji_talib,
    "calculate_supertrend": calculate_supertrend,
    "calculate_vpci": calculate_vpci,
    "calculate_adxr_talib": calculate_adxr_talib,
    "calculate_atr_percent": calculate_atr_percent,
    "calculate_ma": calculate_ma,
    "calculate_roc_threshold": calculate_roc_threshold,
    "calculate_rsi_threshold": calculate_rsi_threshold,
    "calculate_stochastic_momentum": calculate_stochastic_momentum,
    "calculate_squeeze_momentum": calculate_squeeze_momentum,
    "calculate_td_sequential": calculate_td_sequential,
    "calculate_rsid": calculate_rsid,
    "calculate_rsik": calculate_rsik,
    "calculate_ema_cross": calculate_ema_cross,
    "calculate_price_channel": calculate_price_channel,
    "calculate_keltner_channel": calculate_keltner_channel,
    "calculate_momentum_slope": calculate_momentum_slope,
    "calculate_breakout_confirmation": calculate_breakout_confirmation,
    "calculate_rsi_kaufman": calculate_rsi_kaufman
}
INDICATOR_COLUMNS = {
    "calculate_ema_talib": ["close"],
    "calculate_rsi_talib": ["close"],
    "calculate_sma_talib": ["close"],
    "calculate_macd_talib": ["close"],
    "calculate_bbands_talib": ["close"],
    "calculate_atr_talib": ["high", "low", "close"],
    "calculate_stoch_talib": ["high", "low", "close"],
    "calculate_cci_talib": ["high", "low", "close"],
    "calculate_obv_talib": ["close", "volume"],
    "calculate_adx_talib": ["high", "low", "close"],
    "calculate_roc_talib": ["close"],
    "calculate_vpci": ["close", "volume"],
    "calculate_adxr_talib": ["high", "low", "close"],
    "calculate_atr_percent": ["high", "low", "close"],
    "calculate_ma": ["close"],
    "calculate_roc_threshold": ["close"],
    "calculate_rsi_threshold": ["close"],
    "calculate_stochastic_momentum": ["high", "low", "close"],
    "calculate_willr_talib": ["high", "low", "close"],
    "calculate_ultosc_talib": ["high", "low", "close"],
    "calculate_stddev_talib": ["close"],
    "calculate_trange_talib": ["high", "low", "close"],
    "calculate_ad_talib": ["high", "low", "close", "volume"],
    "calculate_adosc_talib": ["high", "low", "close", "volume"],
    "calculate_sar_talib": ["high", "low"],
    "calculate_stochrsi_talib": ["close"],
    "calculate_cmo_talib": ["close"],
    "calculate_mfi_talib": ["high", "low", "close", "volume"],
    "calculate_dx_talib": ["high", "low", "close"],
    "calculate_trix_talib": ["close"],
    "calculate_apo_talib": ["close"],
    "calculate_ppo_talib": ["close"],
    "calculate_aroon_talib": ["high", "low"],
    "calculate_bop_talib": ["open", "high", "low", "close"],
    "calculate_kama_talib": ["close"],
    "calculate_tema_talib": ["close"],
    "calculate_natr_talib": ["high", "low", "close"],
    "calculate_mom_talib": ["close"],
    "calculate_rocr_talib": ["close"],
    "calculate_rocp_talib": ["close"],
    "calculate_plus_di_talib": ["high", "low", "close"],
    "calculate_minus_di_talib": ["high", "low", "close"],
    "calculate_dema_talib": ["close"],
    "calculate_trima_talib": ["close"],
    "calculate_linearreg_talib": ["close"],
    "calculate_linearreg_slope_talib": ["close"],
    "calculate_tsf_talib": ["close"],
    "calculate_var_talib": ["close"],
    "calculate_beta_talib": ["high", "close"],
    "calculate_correl_talib": ["high", "close"],
    "calculate_cdl2crows_talib": ["open", "high", "low", "close"],
    "calculate_cdl3blackcrows_talib": ["open", "high", "low", "close"],
    "calculate_cdl3inside_talib": ["open", "high", "low", "close"],
    "calculate_cdl3linestrike_talib": ["open", "high", "low", "close"],
    "calculate_cdl3outside_talib": ["open", "high", "low", "close"],
    "calculate_cdlabandonedbaby_talib": ["open", "high", "low", "close"],
    "calculate_cdl_doji_talib": ["open", "high", "low", "close"],
    "calculate_supertrend": ["high", "low", "close"],
    "calculate_squeeze_momentum": ["close", "high", "low"],
    "calculate_td_sequential": ["close"],
    "calculate_rsid": ["close"],
    "calculate_rsik": ["close"],
    "calculate_ema_cross": ["close"],
    "calculate_price_channel": ["high", "low"],
    "calculate_keltner_channel": ["high", "low", "close"],
    "calculate_momentum_slope": ["close"],
    "calculate_breakout_confirmation": ["close", "high", "low"],
    "calculate_rsi_kaufman": ["close"]
}
