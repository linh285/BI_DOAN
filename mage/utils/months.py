from datetime import date, timedelta


def month_start(month):
    try:
        first = date.fromisoformat(f"{month}-01")
    except ValueError as error:
        raise ValueError("Expected a calendar month in YYYY-MM format") from error
    if first.isoformat()[:7] != month:
        raise ValueError("Expected a calendar month in YYYY-MM format")
    return first


def missing_months(start, through, published):
    current = month_start(start)
    last = month_start(through)
    missing = []
    while current <= last:
        month = current.isoformat()[:7]
        if month not in published:
            missing.append(month)
        current = (current + timedelta(days=32)).replace(day=1)
    return missing
