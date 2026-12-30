
from datetime import date, datetime
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AnnualPlan(Base):
    __tablename__ = "annual_plans"
    __table_args__ = (
        UniqueConstraint("year", name="annual_plans_year_key"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    year: Mapped[int] = mapped_column(Integer)

    created_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, default=datetime.utcnow
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    months = relationship(
        "MonthlyPlan",
        back_populates="annual_plan",
        cascade="all, delete-orphan",
    )


class MonthlyPlan(Base):
    __tablename__ = "monthly_plans"
    __table_args__ = (
        UniqueConstraint(
            "annual_plan_id", "month",
            name="monthly_plans_annual_plan_id_month_key"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    annual_plan_id: Mapped[int] = mapped_column(
        ForeignKey("annual_plans.id", ondelete="CASCADE"),
    )

    month: Mapped[int] = mapped_column(Integer)
    target: Mapped[float] = mapped_column(Numeric(20, 2), default=0)
    achievement_rate: Mapped[float] = mapped_column(
        Float, default=100
    )

    weekly_shares: Mapped[str] = mapped_column(
        String(100), default="30,25,20,25"
    )

    annual_plan = relationship(
        "AnnualPlan", back_populates="months"
    )


class Gateway(Base):
    __tablename__ = "gateways"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    share_percent: Mapped[float] = mapped_column(Float, default=0)
    settlement_days: Mapped[int] = mapped_column(Integer, default=1)
    fee_percent: Mapped[float] = mapped_column(Float, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)



class GatewayWeeklyShare(Base):
    __tablename__ = "gateway_weekly_shares"
    __table_args__ = (
        UniqueConstraint(
            "year",
            "month",
            "week_number",
            "gateway_id",
            name="uq_gateway_weekly_share",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    year: Mapped[int] = mapped_column(Integer, index=True)
    month: Mapped[int] = mapped_column(Integer)
    week_number: Mapped[int] = mapped_column(Integer)

    gateway_id: Mapped[int] = mapped_column(
        ForeignKey("gateways.id", ondelete="CASCADE"),
        index=True,
    )

    share_percent: Mapped[float] = mapped_column(
        Numeric(5, 2),
        default=0,
    )

    gateway = relationship("Gateway")


class GatewayAnnualWeeklyShare(Base):
    __tablename__ = "gateway_annual_weekly_shares"
    __table_args__ = (
        UniqueConstraint(
            "plan_year",
            "week_start_date",
            "gateway_id",
            name="uq_gateway_annual_weekly_share",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    plan_year: Mapped[int] = mapped_column(Integer, index=True)

    week_start_date: Mapped[date] = mapped_column(Date, index=True)

    gateway_id: Mapped[int] = mapped_column(
        ForeignKey("gateways.id", ondelete="CASCADE"),
        index=True,
    )

    share_percent: Mapped[float] = mapped_column(
        Numeric(5, 2),
        default=0,
    )

    gateway = relationship("Gateway")
    

class WeeklyActualCashIn(Base):
    __tablename__ = "weekly_actual_cashins"
    __table_args__ = (
        UniqueConstraint(
            "plan_year", "plan_month", "week_number",
            name="weekly_actual_cashins_plan_year_plan_month_week_number_key"
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    plan_year: Mapped[int] = mapped_column(Integer)
    plan_month: Mapped[int] = mapped_column(Integer)
    week_number: Mapped[int] = mapped_column(Integer)

    actual_amount: Mapped[float] = mapped_column(
        Numeric(20, 2), default=0
    )

class AnnualWeeklyActualCashIn(Base):
    __tablename__ = "annual_weekly_actual_cashins"
    __table_args__ = (
        UniqueConstraint(
            "plan_year",
            "week_start_date",
            name="uq_annual_weekly_actual_cashin",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    plan_year: Mapped[int] = mapped_column(Integer)

    week_start_date: Mapped[date] = mapped_column(Date)

    actual_amount: Mapped[float] = mapped_column(
        Numeric(20, 2), default=0
    )


class GatewayAnnualWeeklyActualCashIn(Base):
    __tablename__ = "gateway_annual_weekly_actual_cashins"
    __table_args__ = (
        UniqueConstraint(
            "plan_year",
            "week_start_date",
            "gateway_id",
            name="uq_gateway_annual_weekly_actual_cashin",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    plan_year: Mapped[int] = mapped_column(
        Integer,
        index=True,
    )

    week_start_date: Mapped[date] = mapped_column(
        Date,
        index=True,
    )

    gateway_id: Mapped[int] = mapped_column(
        ForeignKey("gateways.id", ondelete="CASCADE"),
        index=True,
    )

    actual_amount: Mapped[float] = mapped_column(
        Numeric(20, 2),
        default=0,
    )

    gateway = relationship("Gateway")


class MarketingMedium(Base):
    __tablename__ = "marketing_media"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class MarketingWeeklyBudget(Base):
    __tablename__ = "marketing_weekly_budgets"
    __table_args__ = (
        UniqueConstraint(
            "year", "month", "medium_id", "week_number",
            name="marketing_weekly_budgets_year_month_medium_id_week_number_key"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    year: Mapped[int] = mapped_column(Integer)
    month: Mapped[int] = mapped_column(Integer)

    medium_id: Mapped[int] = mapped_column(
        ForeignKey("marketing_media.id", ondelete="CASCADE")
    )

    week_number: Mapped[int] = mapped_column(Integer)

    approved_budget: Mapped[float] = mapped_column(
        Numeric(20, 2), default=0
    )
    actual_spend: Mapped[float] = mapped_column(
        Numeric(20, 2), default=0
    )

    medium = relationship("MarketingMedium")

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(
        String(100), unique=True, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="user")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    token_hash: Mapped[str] = mapped_column(
        String(64), unique=True, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    expires_at: Mapped[datetime] = mapped_column(DateTime)

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    user = relationship("User")

class MarketingMonthLock(Base):
    __tablename__ = "marketing_month_locks"
    __table_args__ = (
        UniqueConstraint(
            "year", "month",
            name="uq_marketing_month_lock",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    year: Mapped[int] = mapped_column(Integer)
    month: Mapped[int] = mapped_column(Integer)

    is_locked: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    locked_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    locked_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    unlocked_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    unlocked_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )


class AnnualTargetLock(Base):
    __tablename__ = "annual_target_locks"
    __table_args__ = (
        UniqueConstraint("year", "month", name="uq_annual_target_lock"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    year: Mapped[int] = mapped_column(Integer)
    month: Mapped[int] = mapped_column(Integer)
    is_locked: Mapped[bool] = mapped_column(Boolean, default=False)

    locked_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    locked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    unlocked_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    unlocked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

class MarketingAuditLog(Base):
    __tablename__ = "marketing_audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    action: Mapped[str] = mapped_column(String(50), index=True)

    year: Mapped[int] = mapped_column(Integer, index=True)
    month: Mapped[int] = mapped_column(Integer)

    medium_id: Mapped[int | None] = mapped_column(
        ForeignKey("marketing_media.id", ondelete="SET NULL"),
        nullable=True,
    )

    week_number: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    field_name: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )

    old_value: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    new_value: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    details: Mapped[str | None] = mapped_column(
        String(1000), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )

    user = relationship("User")
    medium = relationship("MarketingMedium")


class MarketingMediumExclusion(Base):
    __tablename__ = "marketing_medium_exclusions"
    __table_args__ = (
        UniqueConstraint(
            "year",
            "month",
            "medium_id",
            name="uq_marketing_medium_exclusion",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    year: Mapped[int] = mapped_column(Integer)
    month: Mapped[int] = mapped_column(Integer)

    medium_id: Mapped[int] = mapped_column(
        ForeignKey("marketing_media.id", ondelete="CASCADE")
    )

    excluded_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    excluded_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
        default=datetime.utcnow,
    )

    medium = relationship("MarketingMedium")
