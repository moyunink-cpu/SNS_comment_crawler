import json
from datetime import datetime, timezone

from sns_comment_crawler.exporters import export_comments
from sns_comment_crawler.models import CommentRecord, CrawlResult, CrawlStatus, Platform, TargetPost
from sns_comment_crawler.storage import Storage


def _result(comment_id: str, content: str) -> CrawlResult:
    target = TargetPost(platform=Platform.BILIBILI, url="https://www.bilibili.com/opus/123", post_id="123", post_type="opus")
    return CrawlResult(
        target=target,
        run_id="run-1",
        status=CrawlStatus.SUCCESS,
        crawled_at=datetime(2026, 5, 24, tzinfo=timezone.utc),
        comments=[
            CommentRecord(
                platform=Platform.BILIBILI,
                post_id="123",
                comment_id=comment_id,
                content=content,
                published_at=datetime(2026, 5, 24, 8, tzinfo=timezone.utc),
            )
        ],
    )


def test_storage_deduplicates_comments(tmp_path):
    storage = Storage(tmp_path / "crawler.sqlite")

    storage.save_result(_result("c1", "first"))
    storage.save_result(_result("c1", "updated"))

    rows = storage.iter_comments()
    assert len(rows) == 1
    assert rows[0].content == "updated"


def test_export_jsonl_and_csv(tmp_path):
    storage = Storage(tmp_path / "crawler.sqlite")
    storage.save_result(_result("c1", "hello"))

    jsonl_path = tmp_path / "comments.jsonl"
    csv_path = tmp_path / "comments.csv"

    assert export_comments(storage, jsonl_path, export_format="jsonl") == 1
    assert json.loads(jsonl_path.read_text(encoding="utf-8").strip())["content"] == "hello"

    assert export_comments(storage, csv_path, export_format="csv") == 1
    assert "comment_id" in csv_path.read_text(encoding="utf-8").splitlines()[0]
