from __future__ import annotations

import csv
import json
from pathlib import Path

from sns_comment_crawler.storage import Storage


EXPORT_FIELDS = [
    "platform",
    "post_id",
    "comment_id",
    "parent_comment_id",
    "author_name",
    "author_id",
    "content",
    "published_at",
    "crawled_at",
]


def export_comments(storage: Storage, output: Path, *, export_format: str) -> int:
    rows = storage.iter_comments()
    output.parent.mkdir(parents=True, exist_ok=True)
    if export_format == "jsonl":
        with output.open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(_row_to_dict(row), ensure_ascii=False) + "\n")
    elif export_format == "csv":
        with output.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=EXPORT_FIELDS)
            writer.writeheader()
            for row in rows:
                writer.writerow(_row_to_dict(row))
    else:
        raise ValueError(f"Unsupported export format: {export_format}")
    return len(rows)


def _row_to_dict(row: object) -> dict[str, str | None]:
    return {
        "platform": row.platform,
        "post_id": row.post_id,
        "comment_id": row.comment_id,
        "parent_comment_id": row.parent_comment_id,
        "author_name": row.author_name,
        "author_id": row.author_id,
        "content": row.content,
        "published_at": row.published_at.isoformat(),
        "crawled_at": row.crawled_at.isoformat(),
    }
