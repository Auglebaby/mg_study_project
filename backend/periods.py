from datetime import date, timedelta


def closed_period(today, cadence):
    if type(today) is not date or cadence not in ("daily", "weekly"):
        raise ValueError("invalid argument")
    back = 1 if cadence == "daily" else today.weekday() + 7
    try:
        start = today - timedelta(days=back)
        end = start if cadence == "daily" else start + timedelta(days=6)
    except OverflowError as exc:
        raise ValueError("date underflow") from exc
    return start.isoformat(), end.isoformat()
