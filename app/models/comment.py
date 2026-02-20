from sqlalchemy import ForeignKey, Index, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Comment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "comments"

    body: Mapped[str] = mapped_column(Text, nullable=False)
    author_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    task_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=True
    )
    incident_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id"), nullable=True
    )

    # Relationships
    author = relationship("User", back_populates="comments", lazy="selectin")
    task = relationship("Task", back_populates="comments", lazy="selectin")
    incident = relationship("Incident", back_populates="comments", lazy="selectin")

    __table_args__ = (
        Index("ix_comments_task", "task_id"),
        Index("ix_comments_incident", "incident_id"),
        Index("ix_comments_author", "author_id"),
    )

    def __repr__(self) -> str:
        return f"<Comment by {self.author_id}>"
