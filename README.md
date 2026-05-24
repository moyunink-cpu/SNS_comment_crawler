# SNS Comment Crawler

CLI-first crawler for saving SNS post snapshots and comments from selected
Bilibili and Xiaohongshu URLs.

The project is intentionally compliant-only: it does not solve CAPTCHAs,
rotate proxies, spoof browser fingerprints, bypass login, or defeat anti-bot
controls. Use platform access you are authorized to use, and expect some pages
to require a normal logged-in browser profile.

## Install

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
playwright install chromium
```

## Initialize Browser Login

Use this when a platform requires login. Log in manually in the opened browser,
then press Enter in the terminal.

```bash
sns-crawler init-browser --platform bilibili --output-dir data
sns-crawler init-browser --platform xhs --output-dir data
```

## Crawl

Create `posts.txt` with one URL per line:

```text
https://www.bilibili.com/opus/123456789
https://www.xiaohongshu.com/explore/65fabc1234567890abcd1234
```

Run a crawl filtered by comment publish date:

```bash
sns-crawler crawl --input-file posts.txt --since 2026-05-01 --until 2026-05-24 --output-dir data
```

Artifacts are saved under:

```text
data/artifacts/{platform}/{post_id}/{run_id}/
```

The SQLite database is saved at:

```text
data/crawler.sqlite
```

## Export

```bash
sns-crawler export --format jsonl --output comments.jsonl
sns-crawler export --format csv --output comments.csv
```
