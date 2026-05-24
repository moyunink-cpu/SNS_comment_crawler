from __future__ import annotations

from sns_comment_crawler.adapters.base import BaseAdapter
from sns_comment_crawler.models import Platform


class XiaohongshuAdapter(BaseAdapter):
    platform = Platform.XHS

    def comment_selectors(self) -> list[str]:
        return [
            ".comment-item",
            ".parent-comment",
            ".comment-inner-container",
            "[class*='comment-item']",
            "[class*='commentItem']",
            "[class*='comment']",
        ]
