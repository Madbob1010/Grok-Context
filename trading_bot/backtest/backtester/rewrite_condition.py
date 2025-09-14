import re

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
