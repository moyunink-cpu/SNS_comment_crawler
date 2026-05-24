from __future__ import annotations

import random
import uuid
from datetime import datetime
from pathlib import Path

from sns_comment_crawler.adapters import adapter_for
from sns_comment_crawler.input_file import read_targets
from sns_comment_crawler.models import CrawlResult
from sns_comment_crawler.storage import Storage


def crawl_targets(
    *,
    input_file: Path,
    output_dir: Path,
    since: datetime,
    until: datetime,
    headless: bool = True,
    min_delay_seconds: float = 2.0,
    max_delay_seconds: float = 5.0,
) -> list[CrawlResult]:
    targets = read_targets(input_file)
    storage = Storage(output_dir / "crawler.sqlite")
    profile_root = output_dir / "browser_profiles"
    results: list[CrawlResult] = []

    for index, target in enumerate(targets):
        run_id = uuid.uuid4().hex
        artifact_dir = output_dir / "artifacts" / target.platform.value / target.post_id / run_id
        adapter = adapter_for(target.platform)(profile_root=profile_root, headless=headless)
        result = adapter.crawl(target, run_id=run_id, artifact_dir=artifact_dir, since=since, until=until)
        storage.save_result(result)
        results.append(result)

        if index < len(targets) - 1:
            delay = random.uniform(min_delay_seconds, max_delay_seconds)
            _sleep(delay)

    return results


def _sleep(delay: float) -> None:
    import time

    time.sleep(delay)
