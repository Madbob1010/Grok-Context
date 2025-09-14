import logging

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

        # �� Results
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
