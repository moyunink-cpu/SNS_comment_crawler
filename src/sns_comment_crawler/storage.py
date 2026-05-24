from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from sqlalchemy import DateTime, String, Text, UniqueConstraint, create_engine, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from sns_comment_crawler.models import CommentRecord, CrawlResult


class Base(DeclarativeBase):
    pass


class CrawlRunRow(Base):
    __tablename__ = "crawl_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), index=True)
    platform: Mapped[str] = mapped_column(String(32), index=True)
    post_id: Mapped[str] = mapped_column(String(128), index=True)
    url: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), index=True)
    crawled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    snapshot_png: Mapped[str | None] = mapped_column(Text)
    snapshot_html: Mapped[str | None] = mapped_column(Text)
    raw_json: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)


class CommentRow(Base):
    __tablename__ = "comments"
    __table_args__ = (UniqueConstraint("platform", "post_id", "comment_id", name="uq_comment_identity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    platform: Mapped[str] = mapped_column(String(32), index=True)
    post_id: Mapped[str] = mapped_column(String(128), index=True)
    comment_id: Mapped[str] = mapped_column(String(256), index=True)
    parent_comment_id: Mapped[str | None] = mapped_column(String(256))
    author_name: Mapped[str | None] = mapped_column(Text)
    author_id: Mapped[str | None] = mapped_column(String(256))
    content: Mapped[str] = mapped_column(Text)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    crawled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    raw_json: Mapped[str] = mapped_column(Text)


class Storage:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{db_path}", future=True)
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(self.engine, expire_on_commit=False, future=True)

    def save_result(self, result: CrawlResult) -> None:
        with self.session_factory() as session:
            session.add(
                CrawlRunRow(
                    run_id=result.run_id,
                    platform=result.target.platform.value,
                    post_id=result.target.post_id,
                    url=str(result.target.url),
                    status=result.status.value,
                    crawled_at=result.crawled_at,
                    snapshot_png=str(result.artifacts.snapshot_png) if result.artifacts else None,
                    snapshot_html=str(result.artifacts.snapshot_html) if result.artifacts else None,
                    raw_json=str(result.artifacts.raw_json) if result.artifacts else None,
                    error_message=result.error_message,
                )
            )
            for comment in result.comments:
                self.upsert_comment(session, comment)
            session.commit()

    def upsert_comment(self, session: Session, comment: CommentRecord) -> None:
        values = {
            "platform": comment.platform.value,
            "post_id": comment.post_id,
            "comment_id": comment.comment_id,
            "parent_comment_id": comment.parent_comment_id,
            "author_name": comment.author_name,
            "author_id": comment.author_id,
            "content": comment.content,
            "published_at": comment.published_at,
            "crawled_at": comment.crawled_at,
            "raw_json": json.dumps(comment.raw, ensure_ascii=False),
        }
        statement = insert(CommentRow).values(**values)
        update_columns = {
            key: statement.excluded[key]
            for key in values
            if key not in {"platform", "post_id", "comment_id"}
        }
        session.execute(
            statement.on_conflict_do_update(
                index_elements=["platform", "post_id", "comment_id"],
                set_=update_columns,
            )
        )

    def iter_comments(self) -> list[CommentRow]:
        with self.session_factory() as session:
            return list(session.scalars(select(CommentRow).order_by(CommentRow.published_at, CommentRow.id)))
