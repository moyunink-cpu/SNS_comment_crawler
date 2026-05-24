from datetime import datetime, timezone

from sns_comment_crawler.adapters.bilibili import _normalize_bilibili_reply
from sns_comment_crawler.models import Platform, TargetPost
from sns_comment_crawler.timeutils import parse_date_bound


def test_bilibili_reply_normalization_includes_nested_replies():
    target = TargetPost(platform=Platform.BILIBILI, url="https://www.bilibili.com/opus/123", post_id="123", post_type="opus")
    reply = {
        "rpid": 1,
        "ctime": int(datetime(2026, 5, 24, 8, tzinfo=timezone.utc).timestamp()),
        "member": {"uname": "alice", "mid": 42},
        "content": {"message": "root"},
        "replies": [
            {
                "rpid": 2,
                "ctime": int(datetime(2026, 5, 24, 9, tzinfo=timezone.utc).timestamp()),
                "member": {"uname": "bob", "mid": 43},
                "content": {"message": "child"},
            }
        ],
    }

    comments = _normalize_bilibili_reply(
        target,
        reply,
        since=parse_date_bound("2026-05-24"),
        until=parse_date_bound("2026-05-24", end_of_day=True),
    )

    assert [comment.content for comment in comments] == ["root", "child"]
    assert comments[1].parent_comment_id == "1"
