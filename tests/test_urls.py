import pytest

from sns_comment_crawler.models import Platform
from sns_comment_crawler.urls import UnsupportedUrlError, parse_target_url


def test_parse_bilibili_opus_url():
    target = parse_target_url("https://www.bilibili.com/opus/123456789")

    assert target.platform == Platform.BILIBILI
    assert target.post_id == "123456789"
    assert target.post_type == "opus"


def test_parse_xhs_note_url():
    target = parse_target_url("https://www.xiaohongshu.com/explore/65fabc1234567890abcd1234")

    assert target.platform == Platform.XHS
    assert target.post_id == "65fabc1234567890abcd1234"
    assert target.post_type == "note"


def test_unsupported_url_raises():
    with pytest.raises(UnsupportedUrlError):
        parse_target_url("https://example.com/post/1")
