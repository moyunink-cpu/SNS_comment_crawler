from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Platform(StrEnum):
    BILIBILI = "bilibili"
    XHS = "xhs"


class CrawlStatus(StrEnum):
    SUCCESS = "success"
    PARTIAL = "partial"
    BLOCKED = "blocked"
    AUTH_REQUIRED = "auth_required"
    ERROR = "error"


class TargetPost(BaseModel):
    platform: Platform
    url: HttpUrl
    post_id: str
    post_type: str | None = None


class ArtifactSet(BaseModel):
    snapshot_png: Path
    snapshot_html: Path
    raw_json: Path

    model_config = ConfigDict(arbitrary_types_allowed=True)


class CommentRecord(BaseModel):
    platform: Platform
    post_id: str
    comment_id: str
    content: str
    published_at: datetime
    crawled_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    parent_comment_id: str | None = None
    author_name: str | None = None
    author_id: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class CrawlResult(BaseModel):
    target: TargetPost
    run_id: str
    status: CrawlStatus
    crawled_at: datetime
    artifacts: ArtifactSet | None = None
    comments: list[CommentRecord] = Field(default_factory=list)
    error_message: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)
