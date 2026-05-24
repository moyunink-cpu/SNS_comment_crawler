from sns_comment_crawler.adapters.base import BaseAdapter
from sns_comment_crawler.adapters.bilibili import BilibiliAdapter
from sns_comment_crawler.adapters.xhs import XiaohongshuAdapter
from sns_comment_crawler.models import Platform


def adapter_for(platform: Platform) -> type[BaseAdapter]:
    if platform == Platform.BILIBILI:
        return BilibiliAdapter
    if platform == Platform.XHS:
        return XiaohongshuAdapter
    raise ValueError(f"Unsupported platform: {platform}")


__all__ = ["BaseAdapter", "BilibiliAdapter", "XiaohongshuAdapter", "adapter_for"]
