from __future__ import annotations

import json
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sns_comment_crawler.models import ArtifactSet, Platform, TargetPost


DEFAULT_TIMEOUT_MS = 45_000


@contextmanager
def persistent_browser(platform: Platform, profile_root: Path, *, headless: bool = True) -> Iterator[object]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Playwright is required. Install dependencies and run `playwright install`.") from exc

    profile_dir = profile_root / platform.value
    profile_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=profile_dir,
            headless=headless,
            viewport={"width": 1440, "height": 1200},
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
        )
        context.set_default_timeout(DEFAULT_TIMEOUT_MS)
        try:
            yield context
        finally:
            context.close()


def capture_snapshot(context: object, target: TargetPost, artifact_dir: Path) -> ArtifactSet:
    artifact_dir.mkdir(parents=True, exist_ok=True)
    page = context.new_page()
    try:
        try:
            page.goto(str(target.url), wait_until="domcontentloaded", timeout=DEFAULT_TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=15_000)
        except Exception:
            # Some SNS pages keep long-polling connections open; DOM content is enough for a snapshot.
            pass

        try:
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(1_500)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(500)
        except Exception:
            pass

        snapshot_png = artifact_dir / "snapshot.png"
        snapshot_html = artifact_dir / "snapshot.html"
        raw_json = artifact_dir / "raw_extraction.json"

        page.screenshot(path=str(snapshot_png), full_page=True)
        snapshot_html.write_text(page.content(), encoding="utf-8")
        raw_json.write_text(json.dumps({"url": str(target.url)}, ensure_ascii=False, indent=2), encoding="utf-8")
        return ArtifactSet(snapshot_png=snapshot_png, snapshot_html=snapshot_html, raw_json=raw_json)
    finally:
        page.close()
