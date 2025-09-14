from itertools import product
import logging

def generate_param_combinations(config: dict) -> list:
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
