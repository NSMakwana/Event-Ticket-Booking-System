"""User ORM model mapped to the `users` table."""

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Enum as SAEnum, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.types import UTCDateTime, UserRole


class User(Base):
    """Registered user entity (`users` table) per specs/01-domain-and-rules.md."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("LENGTH(TRIM(full_name)) >= 1", name="ck_users_full_name_nonempty"),
        CheckConstraint("role IN ('user', 'admin')", name="ck_users_role_valid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SAEnum(
            UserRole,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
            native_enum=False,
            length=16,
        ),
        nullable=False,
        default=UserRole.USER,
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


Index("ix_users_email_lower", func.lower(User.email), unique=True)
