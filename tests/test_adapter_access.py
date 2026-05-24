import pytest

from sns_comment_crawler.adapters.base import AuthRequiredError, BaseAdapter, BlockedError
from sns_comment_crawler.models import Platform


class FakeAdapter(BaseAdapter):
    platform = Platform.XHS


class FakePage:
    def __init__(self, text):
        self.text = text

    def evaluate(self, script):
        return {"url": "https://example.test", "title": "", "text": self.text}


def test_access_issue_detects_blocked_page(tmp_path):
    adapter = FakeAdapter(profile_root=tmp_path)

    with pytest.raises(BlockedError):
        adapter.raise_for_access_issue(FakePage("访问受限，请稍后再试"))


def test_access_issue_detects_auth_required_page(tmp_path):
    adapter = FakeAdapter(profile_root=tmp_path)

    with pytest.raises(AuthRequiredError):
        adapter.raise_for_access_issue(FakePage("请先登录后查看评论"))


def test_access_issue_does_not_reject_generic_login_link(tmp_path):
    adapter = FakeAdapter(profile_root=tmp_path)

    adapter.raise_for_access_issue(FakePage("首页 登录 投稿 评论内容"))
