from sns_comment_crawler.input_file import read_targets


def test_read_targets_ignores_blank_lines_and_comments(tmp_path):
    path = tmp_path / "posts.txt"
    path.write_text(
        "\n# skip me\nhttps://www.bilibili.com/opus/123\nhttps://www.xiaohongshu.com/explore/65fabc1234567890abcd1234\n",
        encoding="utf-8",
    )

    targets = read_targets(path)

    assert [target.post_id for target in targets] == ["123", "65fabc1234567890abcd1234"]
