from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from sns_comment_crawler.browser import persistent_browser
from sns_comment_crawler.crawler import crawl_targets
from sns_comment_crawler.exporters import export_comments
from sns_comment_crawler.models import Platform
from sns_comment_crawler.storage import Storage
from sns_comment_crawler.timeutils import parse_date_bound


app = typer.Typer(help="Collect compliant SNS post snapshots and comments.")


@app.command()
def crawl(
    input_file: Annotated[Path, typer.Option("--input-file", exists=True, readable=True, help="Text file with one post URL per line.")],
    since: Annotated[str, typer.Option("--since", help="Include comments published on or after YYYY-MM-DD.")],
    until: Annotated[str, typer.Option("--until", help="Include comments published on or before YYYY-MM-DD.")],
    output_dir: Annotated[Path, typer.Option("--output-dir", help="Directory for SQLite DB and artifacts.")] = Path("data"),
    headed: Annotated[bool, typer.Option("--headed", help="Show the browser while crawling.")] = False,
) -> None:
    since_dt = parse_date_bound(since)
    until_dt = parse_date_bound(until, end_of_day=True)
    if since_dt > until_dt:
        raise typer.BadParameter("--since must be earlier than or equal to --until")

    results = crawl_targets(
        input_file=input_file,
        output_dir=output_dir,
        since=since_dt,
        until=until_dt,
        headless=not headed,
    )
    for result in results:
        typer.echo(
            f"{result.target.platform.value}:{result.target.post_id} "
            f"{result.status.value} comments={len(result.comments)} run_id={result.run_id}"
        )


@app.command("init-browser")
def init_browser(
    platform: Annotated[Platform, typer.Option("--platform", help="Platform browser profile to initialize.")],
    output_dir: Annotated[Path, typer.Option("--output-dir", help="Directory containing browser profiles.")] = Path("data"),
) -> None:
    start_url = "https://www.bilibili.com/" if platform == Platform.BILIBILI else "https://www.xiaohongshu.com/"
    profile_root = output_dir / "browser_profiles"
    typer.echo(f"Opening {platform.value} browser profile. Log in manually, then press Enter here to close it.")
    with persistent_browser(platform, profile_root, headless=False) as context:
        page = context.new_page()
        page.goto(start_url, wait_until="domcontentloaded")
        input()


@app.command()
def export(
    output: Annotated[Path, typer.Option("--output", help="Output file path.")],
    export_format: Annotated[str, typer.Option("--format", help="jsonl or csv.")] = "jsonl",
    db: Annotated[Path, typer.Option("--db", help="SQLite database path.")] = Path("data/crawler.sqlite"),
) -> None:
    if export_format not in {"jsonl", "csv"}:
        raise typer.BadParameter("--format must be jsonl or csv")
    count = export_comments(Storage(db), output, export_format=export_format)
    typer.echo(f"Exported {count} comments to {output}")
