from datetime import datetime, timezone

from sns_comment_crawler.timeutils import is_in_window, parse_date_bound, parse_platform_time


def test_parse_date_bound_uses_china_day_boundaries():
    since = parse_date_bound("2026-05-24")
    until = parse_date_bound("2026-05-24", end_of_day=True)

    assert since.isoformat() == "2026-05-23T16:00:00+00:00"
    assert until.isoformat().startswith("2026-05-24T15:59:59")


def test_comment_time_filter():
    since = parse_date_bound("2026-05-24")
    until = parse_date_bound("2026-05-24", end_of_day=True)
    value = parse_platform_time("2026-05-24 12:00")

    assert value is not None
    assert is_in_window(value, since, until)


def test_relative_time_parsing():
    now = datetime(2026, 5, 24, 12, 0, tzinfo=timezone.utc)

    assert parse_platform_time("2小时前", now=now).isoformat() == "2026-05-24T10:00:00+00:00"
