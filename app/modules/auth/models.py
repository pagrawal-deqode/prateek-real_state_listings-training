from datetime import datetime

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class RevokedToken(TimestampMixin, Base):
    __tablename__ = "revoked_tokens"

    __table_args__ = (
        UniqueConstraint("jti", name="uq_revoked_tokens_jti"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    jti: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    token_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )