from decimal import Decimal, InvalidOperation

_CURRENCY_MARKS = ("₹", "Rs")


def _strip_currency(text):
    cleaned = text.strip()
    for mark in _CURRENCY_MARKS:
        cleaned = cleaned.replace(mark, "")
    return cleaned.strip()


def parse_amount(value):
    """Parse a payment amount into a positive Decimal, or raise ValueError."""
    if isinstance(value, bool) or value is None:
        raise ValueError("bad amount")
    if isinstance(value, (int, float, Decimal)):
        text = str(value)
    elif isinstance(value, str):
        text = _strip_currency(value)
    else:
        raise ValueError("bad amount")
    try:
        amount = Decimal(text)
    except InvalidOperation:
        raise ValueError("bad amount") from None
    if not amount.is_finite() or amount <= 0:
        raise ValueError("bad amount")
    if amount.as_tuple().exponent < -2:
        raise ValueError("bad amount")
    return amount


def to_float(value):
    return float(parse_amount(value))


def round_rupees(value):
    return round(to_float(value), 2)


def as_money(value):
    return f"{round(to_float(value), 2):.2f}"
