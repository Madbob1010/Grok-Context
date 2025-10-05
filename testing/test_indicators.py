import logging
import platform
import sys
import torch
from colorama import Fore, Style
import talib
import numpy as np
import os
# Function to validate the output of various trading indicators
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from trading_bot.utils.helpers import validate_indicator_output
from trading_bot.utils.helpers import (
    calculate_ema_talib, calculate_rsi_talib, calculate_sma_talib, calculate_macd_talib,
    calculate_bbands_talib, calculate_atr_talib, calculate_stoch_talib, calculate_cci_talib,
    calculate_obv_talib, calculate_adx_talib, calculate_roc_talib, calculate_willr_talib,
    calculate_ultosc_talib, calculate_stddev_talib, calculate_trange_talib, calculate_ad_talib,
    calculate_adosc_talib, calculate_sar_talib, calculate_stochrsi_talib, calculate_cmo_talib,
    calculate_mfi_talib, calculate_dx_talib, calculate_trix_talib, calculate_apo_talib,
    calculate_ppo_talib, calculate_aroon_talib, calculate_bop_talib, calculate_kama_talib,
    calculate_tema_talib, calculate_natr_talib, calculate_mom_talib, calculate_rocr_talib,
    calculate_rocp_talib, calculate_plus_di_talib, calculate_minus_di_talib, calculate_adx_talib,
    calculate_dema_talib, calculate_trima_talib, calculate_linearreg_talib,
    calculate_linearreg_slope_talib, calculate_tsf_talib, calculate_var_talib,
    calculate_beta_talib, calculate_correl_talib, calculate_cdl2crows_talib,
    calculate_cdl3blackcrows_talib, calculate_cdl3inside_talib, calculate_cdl3linestrike_talib,
    calculate_cdl3outside_talib, calculate_cdlabandonedbaby_talib, calculate_cdl_doji_talib
)



if __name__ == "__main__":
    # Update test data and TEST_INDICATORS to include new indicators
    np.random.seed(42)
    close = np.array([100.0 + np.sin(i/5) + np.random.normal(0, 0.5) for i in range(50)], dtype=np.float64)
    open = close + np.random.normal(0, 0.5, 50)
    high = np.maximum(open, close) + np.abs(np.random.normal(0, 0.5, 50))
    low = np.minimum(open, close) - np.abs(np.random.normal(0, 0.5, 50))
    volume = np.array([1000 + i * 10 for i in range(50)], dtype=np.float64)

    TEST_INDICATORS = [
        # Existing indicators minus VORTEX...
    ("EMA", calculate_ema_talib, {"close": close, "length": 7}),
    ("RSI", calculate_rsi_talib, {"close": close, "length": 7}),
    ("SMA", calculate_sma_talib, {"close": close, "timeperiod": 7}),
    ("MACD", calculate_macd_talib, {"close": close, "fastperiod": 6, "slowperiod": 13, "signalperiod": 4}),
    ("BBANDS", calculate_bbands_talib, {"close": close, "timeperiod": 10, "nbdevup": 2.0, "nbdevdn": 2.0}),
    ("ATR", calculate_atr_talib, {"high": high, "low": low, "close": close, "timeperiod": 7}),
    ("STOCH", calculate_stoch_talib, {"high": high, "low": low, "close": close, "fastk_period": 7, "slowk_period": 3, "slowd_period": 3}),
    ("CCI", calculate_cci_talib, {"high": high, "low": low, "close": close, "timeperiod": 7}),
    ("OBV", calculate_obv_talib, {"close": close, "volume": volume}),
    ("ADX", calculate_adx_talib, {"high": high, "low": low, "close": close, "timeperiod": 7}),
    ("ROC", calculate_roc_talib, {"close": close, "timeperiod": 7}),
    ("WILLR", calculate_willr_talib, {"high": high, "low": low, "close": close, "timeperiod": 7}),
    ("ULTOSC", calculate_ultosc_talib, {"high": high, "low": low, "close": close, "timeperiod1": 7, "timeperiod2": 14, "timeperiod3": 28}),
    ("STDDEV", calculate_stddev_talib, {"close": close, "timeperiod": 7}),
    ("TRANGE", calculate_trange_talib, {"high": high, "low": low, "close": close}),
    ("AD", calculate_ad_talib, {"high": high, "low": low, "close": close, "volume": volume}),
    ("ADOSC", calculate_adosc_talib, {"high": high, "low": low, "close": close, "volume": volume, "fastperiod": 3, "slowperiod": 10}),
    ("SAR", calculate_sar_talib, {"high": high, "low": low, "acceleration": 0.02, "maximum": 0.2}),
    ("STOCHRSI", calculate_stochrsi_talib, {"close": close, "timeperiod": 7, "fastk_period": 5, "fastd_period": 3}),
    ("CMO", calculate_cmo_talib, {"close": close, "timeperiod": 7}),
    ("MFI", calculate_mfi_talib, {"high": high, "low": low, "close": close, "volume": volume, "timeperiod": 7}),
    ("DX", calculate_dx_talib, {"high": high, "low": low, "close": close, "timeperiod": 7}),
    ("TRIX", calculate_trix_talib, {"close": close, "timeperiod": 7}),
    ("APO", calculate_apo_talib, {"close": close, "fastperiod": 6, "slowperiod": 13}),
    ("PPO", calculate_ppo_talib, {"close": close, "fastperiod": 6, "slowperiod": 13}),
    ("AROON", calculate_aroon_talib, {"high": high, "low": low, "timeperiod": 7}),
    ("BOP", calculate_bop_talib, {"open": open, "high": high, "low": low, "close": close}),
    ("KAMA", calculate_kama_talib, {"close": close, "timeperiod": 7}),
    ("TEMA", calculate_tema_talib, {"close": close, "timeperiod": 7}),
    ("NATR", calculate_natr_talib, {"high": high, "low": low, "close": close, "timeperiod": 7}),
    ("MOM", calculate_mom_talib, {"close": close, "timeperiod": 7}),
    ("ROCR", calculate_rocr_talib, {"close": close, "timeperiod": 7}),
    ("ROCP", calculate_rocp_talib, {"close": close, "timeperiod": 7}),
    ("PLUS_DI", calculate_plus_di_talib, {"high": high, "low": low, "close": close, "timeperiod": 7}),
    ("MINUS_DI", calculate_minus_di_talib, {"high": high, "low": low, "close": close, "timeperiod": 7}),
    ("ADXR", calculate_adx_talib, {"high": high, "low": low, "close": close, "timeperiod": 7}),
    ("DEMA", calculate_dema_talib, {"close": close, "timeperiod": 7}),
    ("TRIMA", calculate_trima_talib, {"close": close, "timeperiod": 7}),
    ("LINEARREG", calculate_linearreg_talib, {"close": close, "timeperiod": 7}),
    ("LINEARREG_SLOPE", calculate_linearreg_slope_talib, {"close": close, "timeperiod": 7}),
    ("TSF", calculate_tsf_talib, {"close": close, "timeperiod": 7}),
    ("VAR", calculate_var_talib, {"close": close, "timeperiod": 7}),
    ("BETA", calculate_beta_talib, {"high": high, "close": close, "timeperiod": 7}),
    ("CORREL", calculate_correl_talib, {"high": high, "close": close, "timeperiod": 7}),
    ("CDL2CROWS", calculate_cdl2crows_talib, {"open": open, "high": high, "low": low, "close": close}),
    ("CDL3BLACKCROWS", calculate_cdl3blackcrows_talib, {"open": open, "high": high, "low": low, "close": close}),
    ("CDL3INSIDE", calculate_cdl3inside_talib, {"open": open, "high": high, "low": low, "close": close}),
    ("CDL3LINESTRIKE", calculate_cdl3linestrike_talib, {"open": open, "high": high, "low": low, "close": close}),
    ("CDL3OUTSIDE", calculate_cdl3outside_talib, {"open": open, "high": high, "low": low, "close": close}),
    ("CDLABANDONEDBABY", calculate_cdlabandonedbaby_talib, {"open": open, "high": high, "low": low, "close": close, "penetration": 0.3}),
    ("CDLDOJI", calculate_cdl_doji_talib, {"open": open, "high": high, "low": low, "close": close}),
    ]

    for name, func, kwargs in TEST_INDICATORS:
        try:
            result = func(**kwargs, trim_nans=False)
            print(f"{name}: {result}")
            validate_indicator_output(name, result)
        except Exception as e:
            print(f"{Fore.RED}{name} failed: {e}{Style.RESET_ALL}")