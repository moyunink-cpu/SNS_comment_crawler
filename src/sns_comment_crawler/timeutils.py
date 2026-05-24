from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta, timezone


CHINA_TZ = timezone(timedelta(hours=8))


def parse_date_bound(value: str, *, end_of_day: bool = False) -> datetime:
    parsed = date.fromisoformat(value)
    bound_time = time.max if end_of_day else time.min
    return datetime.combine(parsed, bound_time, tzinfo=CHINA_TZ).astimezone(timezone.utc)


def is_in_window(value: datetime, since: datetime, until: datetime) -> bool:
    aware_value = ensure_utc(value)
    return since <= aware_value <= until


def ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=CHINA_TZ).astimezone(timezone.utc)
    return value.astimezone(timezone.utc)


def parse_platform_time(value: object, *, now: datetime | None = None) -> datetime | None:
    if value is None:
        return None
    now = ensure_utc(now or datetime.now(timezone.utc))

    if isinstance(value, datetime):
        return ensure_utc(value)

    if isinstance(value, (int, float)):
        if value > 10_000_000_000:
            value = value / 1000
        return datetime.fromtimestamp(value, tz=timezone.utc)

    text = str(value).strip()
    if not text:
        return None

    if text.isdigit():
        return parse_platform_time(int(text), now=now)

    if text in {"刚刚", "just now"}:
        return now

    try:
        iso_value = text.replace("Z", "+00:00")
        return ensure_utc(datetime.fromisoformat(iso_value))
    except ValueError:
        pass

    relative_patterns = [
        (r"(\d+)\s*分钟前", "minutes"),
        (r"(\d+)\s*小时前", "hours"),
        (r"(\d+)\s*天前", "days"),
        (r"(\d+)\s*minutes?\s+ago", "minutes"),
        (r"(\d+)\s*hours?\s+ago", "hours"),
        (r"(\d+)\s*days?\s+ago", "days"),
    ]
    for pattern, unit in relative_patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return now - timedelta(**{unit: int(match.group(1))})

    if text.startswith("昨天"):
        hhmm = re.search(r"(\d{1,2}):(\d{2})", text)
        local_now = now.astimezone(CHINA_TZ)
        local_date = local_now.date() - timedelta(days=1)
        hour = int(hhmm.group(1)) if hhmm else 0
        minute = int(hhmm.group(2)) if hhmm else 0
        return datetime.combine(local_date, time(hour, minute), tzinfo=CHINA_TZ).astimezone(timezone.utc)

    normalized = text.replace("/", "-").replace(".", "-")
    candidates = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%m-%d %H:%M",
        "%m-%d",
    ]
    for fmt in candidates:
        try:
            parsed = datetime.strptime(normalized, fmt)
        except ValueError:
            continue
        if "%Y" not in fmt:
            parsed = parsed.replace(year=now.astimezone(CHINA_TZ).year)
        return parsed.replace(tzinfo=CHINA_TZ).astimezone(timezone.utc)

    return None
