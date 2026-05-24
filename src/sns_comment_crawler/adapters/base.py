from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sns_comment_crawler.browser import capture_snapshot, persistent_browser
from sns_comment_crawler.models import CommentRecord, CrawlResult, CrawlStatus, Platform, TargetPost
from sns_comment_crawler.timeutils import is_in_window, parse_platform_time


class BaseAdapter:
    platform: Platform

    def __init__(self, *, profile_root: Path, headless: bool = True) -> None:
        self.profile_root = profile_root
        self.headless = headless

    def crawl(
        self,
        target: TargetPost,
        *,
        run_id: str,
        artifact_dir: Path,
        since: datetime,
        until: datetime,
    ) -> CrawlResult:
        crawled_at = datetime.now(timezone.utc)
        artifacts = None
        try:
            with persistent_browser(self.platform, self.profile_root, headless=self.headless) as context:
                artifacts = capture_snapshot(context, target, artifact_dir)
                comments = self.collect_comments(target, context=context, since=since, until=until)
                write_raw_extraction(artifacts.raw_json, target=target, comments=comments)
        except AuthRequiredError as exc:
            return CrawlResult(
                target=target,
                run_id=run_id,
                status=CrawlStatus.AUTH_REQUIRED,
                crawled_at=crawled_at,
                artifacts=artifacts,
                error_message=str(exc),
            )
        except BlockedError as exc:
            return CrawlResult(
                target=target,
                run_id=run_id,
                status=CrawlStatus.BLOCKED,
                crawled_at=crawled_at,
                artifacts=artifacts,
                error_message=str(exc),
            )
        except Exception as exc:
            return CrawlResult(
                target=target,
                run_id=run_id,
                status=CrawlStatus.ERROR,
                crawled_at=crawled_at,
                artifacts=artifacts,
                error_message=str(exc),
            )

        status = CrawlStatus.SUCCESS if comments else CrawlStatus.PARTIAL
        return CrawlResult(
            target=target,
            run_id=run_id,
            status=status,
            crawled_at=crawled_at,
            artifacts=artifacts,
            comments=comments,
        )

    def collect_comments(
        self,
        target: TargetPost,
        *,
        context: object,
        since: datetime,
        until: datetime,
    ) -> list[CommentRecord]:
        page = context.new_page()
        try:
            page.goto(str(target.url), wait_until="domcontentloaded")
            page.wait_for_timeout(2_000)
            for _ in range(4):
                page.evaluate("window.scrollBy(0, Math.max(window.innerHeight, 900))")
                page.wait_for_timeout(1_000)
            raw_comments = self.extract_visible_comments(page)
            if not raw_comments:
                self.raise_for_access_issue(page)
        finally:
            page.close()
        return self.normalize_visible_comments(target, raw_comments, since=since, until=until)

    def extract_visible_comments(self, page: object) -> list[dict[str, Any]]:
        selectors = self.comment_selectors()
        script = """
        (selectors) => {
          const nodes = [];
          for (const selector of selectors) {
            document.querySelectorAll(selector).forEach((node) => {
              if (!nodes.includes(node)) nodes.push(node);
            });
          }
          return nodes.map((node) => {
            const text = node.innerText || node.textContent || "";
            const timeNode = node.querySelector("time, [datetime], [class*='time'], [class*='date']");
            const authorNode = node.querySelector("[class*='user'], [class*='author'], [class*='name'], a");
            return {
              id: node.getAttribute("data-id") || node.getAttribute("data-comment-id") || node.id || "",
              text,
              published_at: timeNode ? (timeNode.getAttribute("datetime") || timeNode.textContent || "") : "",
              author_name: authorNode ? (authorNode.textContent || "").trim() : "",
              raw_html: node.outerHTML
            };
          }).filter((item) => item.text.trim().length > 0);
        }
        """
        return page.evaluate(script, selectors)

    def comment_selectors(self) -> list[str]:
        return ["[class*='comment']", "[class*='reply']"]

    def raise_for_access_issue(self, page: object) -> None:
        snapshot = page.evaluate(
            """() => ({
              url: window.location.href,
              title: document.title || "",
              text: (document.body && document.body.innerText || "").slice(0, 3000)
            })"""
        )
        haystack = "\n".join(str(snapshot.get(key, "")) for key in ["url", "title", "text"]).lower()
        auth_markers = ["sign in to continue", "请先登录", "请登录后", "验证码", "captcha"]
        blocked_markers = ["访问受限", "too many requests", "rate limit", "风控", "安全验证", "412"]
        if any(marker in haystack for marker in blocked_markers):
            raise BlockedError("Platform access appears blocked or rate-limited.")
        if any(marker in haystack for marker in auth_markers):
            raise AuthRequiredError("Platform requires manual login or verification in the browser profile.")

    def normalize_visible_comments(
        self,
        target: TargetPost,
        raw_comments: list[dict[str, Any]],
        *,
        since: datetime,
        until: datetime,
    ) -> list[CommentRecord]:
        normalized: list[CommentRecord] = []
        seen: set[str] = set()
        for raw in raw_comments:
            published_at = parse_platform_time(raw.get("published_at"))
            if published_at is None or not is_in_window(published_at, since, until):
                continue
            content = _clean_text(str(raw.get("text") or ""))
            if not content:
                continue
            comment_id = str(raw.get("id") or "") or stable_comment_id(target.platform, target.post_id, content, published_at)
            if comment_id in seen:
                continue
            seen.add(comment_id)
            normalized.append(
                CommentRecord(
                    platform=target.platform,
                    post_id=target.post_id,
                    comment_id=comment_id,
                    content=content,
                    published_at=published_at,
                    author_name=str(raw.get("author_name") or "") or None,
                    raw=raw,
                )
            )
        return normalized


class AuthRequiredError(RuntimeError):
    pass


class BlockedError(RuntimeError):
    pass


def stable_comment_id(platform: Platform, post_id: str, content: str, published_at: datetime) -> str:
    payload = f"{platform.value}:{post_id}:{published_at.isoformat()}:{content}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:24]


def _clean_text(value: str) -> str:
    return "\n".join(line.strip() for line in value.splitlines() if line.strip())


def write_raw_extraction(path: Path, *, target: TargetPost, comments: list[CommentRecord]) -> None:
    payload = {
        "platform": target.platform.value,
        "post_id": target.post_id,
        "url": str(target.url),
        "comments": [comment.model_dump(mode="json") for comment in comments],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
