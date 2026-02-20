from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Project(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    owner_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    # Relationships
    owner = relationship("User", back_populates="projects", lazy="selectin")
    tasks = relationship("Task", back_populates="project", lazy="selectin")
    incidents = relationship("Incident", back_populates="project", lazy="selectin")

    __table_args__ = (Index("ix_projects_owner", "owner_id"),)

    def __repr__(self) -> str:
        return f"<Project {self.name}>"
