from __future__ import annotations

from pathlib import Path

from sns_comment_crawler.models import TargetPost
from sns_comment_crawler.urls import parse_target_url


def read_targets(path: Path) -> list[TargetPost]:
    targets: list[TargetPost] = []
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            targets.append(parse_target_url(line))
        except ValueError as exc:
            raise ValueError(f"{path}:{line_number}: {exc}") from exc
    return targets
