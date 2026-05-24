from __future__ import annotations

import re
from urllib.parse import urlparse

from sns_comment_crawler.models import Platform, TargetPost


class UnsupportedUrlError(ValueError):
    pass


def parse_target_url(url: str) -> TargetPost:
    parsed = urlparse(url.strip())
    host = parsed.netloc.lower()
    path = parsed.path.rstrip("/")

    if "bilibili.com" in host:
        post_id, post_type = _parse_bilibili_path(path)
        return TargetPost(platform=Platform.BILIBILI, url=url, post_id=post_id, post_type=post_type)

    if "xiaohongshu.com" in host or "xhslink.com" in host:
        post_id, post_type = _parse_xhs_path(path)
        return TargetPost(platform=Platform.XHS, url=url, post_id=post_id, post_type=post_type)

    raise UnsupportedUrlError(f"Unsupported platform for URL: {url}")


def _parse_bilibili_path(path: str) -> tuple[str, str]:
    patterns = [
        (r"/opus/(\d+)$", "opus"),
        (r"/dynamic/(\d+)$", "dynamic"),
        (r"/(\d+)$", "dynamic"),
        (r"/video/(BV[a-zA-Z0-9]+)$", "video"),
        (r"/video/(av\d+)$", "video"),
    ]
    for pattern, post_type in patterns:
        match = re.search(pattern, path)
        if match:
            return match.group(1), post_type
    raise UnsupportedUrlError(f"Could not extract Bilibili post id from path: {path}")


def _parse_xhs_path(path: str) -> tuple[str, str]:
    patterns = [
        (r"/explore/([A-Za-z0-9]+)$", "note"),
        (r"/discovery/item/([A-Za-z0-9]+)$", "note"),
        (r"/user/profile/[^/]+/([A-Za-z0-9]+)$", "note"),
        (r"/([A-Za-z0-9]{12,})$", "note"),
    ]
    for pattern, post_type in patterns:
        match = re.search(pattern, path)
        if match:
            return match.group(1), post_type
    raise UnsupportedUrlError(f"Could not extract Xiaohongshu note id from path: {path}")
