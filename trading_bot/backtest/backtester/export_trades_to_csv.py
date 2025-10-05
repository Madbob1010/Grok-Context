import pandas as pd

def export_trades_to_csv(entries: pd.Series, exits: pd.Series, df: pd.DataFrame, symbol: str, filepath: str):
    trades = []
    ticket_counter = 10000  # Starting ticket ID

    entry_times = entries[entries].index
    exit_times = exits[exits].index

    paired_exits = iter(exit_times)

    for entry_time in entry_times:
        try:
            exit_time = next(paired_exits)
            entry_val = df.loc[entry_time, 'close']
            exit_val = df.loc[exit_time, 'close']
            if isinstance(entry_val, (int, float, complex)):
                entry_price = float(entry_val.real if isinstance(entry_val, complex) else entry_val)
            else:
                raise TypeError(f"Entry value at {entry_time} is not a numeric type: {type(entry_val)}")

            if isinstance(exit_val, (int, float, complex)):
                exit_price = float(exit_val.real if isinstance(exit_val, complex) else exit_val)
            else:
                raise TypeError(f"Exit value at {exit_time} is not a numeric type: {type(exit_val)}")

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
