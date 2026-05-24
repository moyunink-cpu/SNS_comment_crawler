from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx

from sns_comment_crawler.adapters.base import BaseAdapter
from sns_comment_crawler.models import CommentRecord, Platform, TargetPost
from sns_comment_crawler.timeutils import is_in_window, parse_platform_time


class BilibiliAdapter(BaseAdapter):
    platform = Platform.BILIBILI

    def collect_comments(
        self,
        target: TargetPost,
        *,
        context: object,
        since: datetime,
        until: datetime,
    ) -> list[CommentRecord]:
        api_comments = self.collect_public_api_comments(target, since=since, until=until)
        if api_comments:
            return api_comments
        return super().collect_comments(target, context=context, since=since, until=until)

    def collect_public_api_comments(
        self,
        target: TargetPost,
        *,
        since: datetime,
        until: datetime,
    ) -> list[CommentRecord]:
        comment_type = _comment_type_for(target)
        if comment_type is None:
            return []

        comments: list[CommentRecord] = []
        page_num = 1
        try:
            with httpx.Client(timeout=20.0, follow_redirects=True) as client:
                while page_num <= 50:
                    response = client.get(
                        "https://api.bilibili.com/x/v2/reply",
                        params={
                            "type": comment_type,
                            "oid": target.post_id,
                            "sort": 2,
                            "pn": page_num,
                            "ps": 20,
                        },
                        headers={"User-Agent": "sns-comment-crawler/0.1"},
                    )
                    if response.status_code in {401, 403, 412, 429}:
                        break
                    response.raise_for_status()
                    payload = response.json()
                    if payload.get("code") != 0:
                        break
                    replies = (payload.get("data") or {}).get("replies") or []
                    if not replies:
                        break
                    for reply in replies:
                        comments.extend(_normalize_bilibili_reply(target, reply, since=since, until=until))
                    page_num += 1
        except (httpx.HTTPError, ValueError):
            return []
        return comments

    def comment_selectors(self) -> list[str]:
        return [
            ".reply-item",
            ".sub-reply-item",
            ".bb-comment",
            "[class*='reply-item']",
            "[class*='comment-item']",
        ]


def _comment_type_for(target: TargetPost) -> int | None:
    if target.post_type == "video":
        return 1
    if target.post_type in {"opus", "dynamic"}:
        return 17
    return None


def _normalize_bilibili_reply(
    target: TargetPost,
    reply: dict[str, Any],
    *,
    since: datetime,
    until: datetime,
    parent_comment_id: str | None = None,
) -> list[CommentRecord]:
    published_at = parse_platform_time(reply.get("ctime"))
    if published_at is None:
        return []

    records: list[CommentRecord] = []
    if is_in_window(published_at, since, until):
        member = reply.get("member") or {}
        content = (reply.get("content") or {}).get("message") or ""
        rpid = reply.get("rpid")
        records.append(
            CommentRecord(
                platform=Platform.BILIBILI,
                post_id=target.post_id,
                comment_id=str(rpid) if rpid is not None else f"missing-rpid-{published_at.timestamp()}",
                parent_comment_id=parent_comment_id,
                author_name=member.get("uname"),
                author_id=str(member.get("mid")) if member.get("mid") else None,
                content=content,
                published_at=published_at,
                raw=reply,
            )
        )

    for child in reply.get("replies") or []:
        records.extend(
            _normalize_bilibili_reply(
                target,
                child,
                since=since,
                until=until,
                parent_comment_id=str(reply.get("rpid")),
            )
        )
    return records
