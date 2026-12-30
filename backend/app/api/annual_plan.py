
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import AnnualPlan, MonthlyPlan, AnnualTargetLock, User
from app.api.auth import get_current_user, get_admin_user
from app.schemas import AnnualPlanInput


router = APIRouter(prefix="/annual-plan", tags=["Annual Plan"])

DEFAULT_SHARES = [30, 25, 20, 25]


def parse_shares(value: str):
    return [float(x) for x in value.split(",")]


@router.get("/{year}")
def get_annual_plan(
    year: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    plan = (
        db.query(AnnualPlan)
        .filter(AnnualPlan.year == year)
        .first()
    )

    if not plan:
        return {
            "year": year,
            "months": [],
        }

    months = []

    for item in plan.months:
        lock = db.query(AnnualTargetLock).filter(
            AnnualTargetLock.year == year,
            AnnualTargetLock.month == item.month,
        ).first()
        forecast = (
            float(item.target)
            * float(item.achievement_rate)
            / 100
        )

        months.append({
            "month": item.month,
            "is_locked": lock.is_locked if lock else False,
            "target": float(item.target),
            "achievement_rate": item.achievement_rate,
            "forecast": forecast,
            "weekly_shares": parse_shares(item.weekly_shares),
        })

    return {
        "id": plan.id,
        "year": plan.year,
        "months": months,
    }


@router.put("/{year}")
def save_annual_plan(
    year: int,
    payload: AnnualPlanInput,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if payload.year != year:
        raise HTTPException(
            status_code=400,
            detail="Year in URL and body must match.",
        )

    plan = (
        db.query(AnnualPlan)
        .filter(AnnualPlan.year == year)
        .first()
    )

    if not plan:
        plan = AnnualPlan(year=year)
        db.add(plan)
        db.flush()

    for month_data in payload.months:
        if month_data.weekly_shares is None:
            shares = DEFAULT_SHARES
        else:
            shares = month_data.weekly_shares

        if (
            len(shares) != 4
            or any(x < 0 for x in shares)
            or abs(sum(shares) - 100) > 0.01
        ):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid weekly shares for month {month_data.month}",
            )

        monthly = (
            db.query(MonthlyPlan)
            .filter(
                MonthlyPlan.annual_plan_id == plan.id,
                MonthlyPlan.month == month_data.month,
            )
            .first()
        )

        lock = db.query(AnnualTargetLock).filter(
            AnnualTargetLock.year == year,
            AnnualTargetLock.month == month_data.month,
        ).first()

        current_target = float(monthly.target) if monthly else 0.0

        if (
            lock
            and lock.is_locked
            and user.role != "admin"
            and float(month_data.target) != current_target
        ):
            raise HTTPException(
                status_code=403,
                detail=f"Sales target for month {month_data.month} is locked. Admin access required.",
            )

        if not monthly:
            monthly = MonthlyPlan(
                annual_plan_id=plan.id,
                month=month_data.month,
            )
            db.add(monthly)

        monthly.target = month_data.target
        monthly.achievement_rate = month_data.achievement_rate
        monthly.weekly_shares = ",".join(
            str(x) for x in shares
        )

    db.commit()

    return {
        "message": "Annual plan saved successfully",
        "year": year,
    }


@router.delete("/{year}/month/{month}")
def delete_month_plan(
    year: int,
    month: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    plan = (
        db.query(AnnualPlan)
        .filter(AnnualPlan.year == year)
        .first()
    )

    if not plan:
        raise HTTPException(404, "Annual plan not found")

    monthly = (
        db.query(MonthlyPlan)
        .filter(
            MonthlyPlan.annual_plan_id == plan.id,
            MonthlyPlan.month == month,
        )
        .first()
    )

    if not monthly:
        raise HTTPException(404, "Monthly plan not found")

    lock = db.query(AnnualTargetLock).filter(
        AnnualTargetLock.year == year,
        AnnualTargetLock.month == month,
    ).first()

    if lock and lock.is_locked and user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="This sales target is locked. Admin access required to delete it.",
        )

    db.delete(monthly)
    db.commit()

    return {"message": "Monthly plan deleted"}


def validate_month(month: int):
    if month < 1 or month > 12:
        raise HTTPException(status_code=400, detail="Invalid month")


@router.get("/lock/{year}/{month}")
def get_target_lock(
    year: int,
    month: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    validate_month(month)

    lock = db.query(AnnualTargetLock).filter(
        AnnualTargetLock.year == year,
        AnnualTargetLock.month == month,
    ).first()

    return {
        "year": year,
        "month": month,
        "is_locked": lock.is_locked if lock else False,
        "locked_by": lock.locked_by if lock else None,
        "locked_at": lock.locked_at if lock else None,
        "unlocked_by": lock.unlocked_by if lock else None,
        "unlocked_at": lock.unlocked_at if lock else None,
    }


@router.put("/lock/{year}/{month}")
def lock_target(
    year: int,
    month: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    validate_month(month)

    lock = db.query(AnnualTargetLock).filter(
        AnnualTargetLock.year == year,
        AnnualTargetLock.month == month,
    ).first()

    if not lock:
        lock = AnnualTargetLock(year=year, month=month)
        db.add(lock)

    lock.is_locked = True
    lock.locked_by = admin.id
    lock.locked_at = datetime.utcnow()

    db.commit()
    db.refresh(lock)

    return {
        "year": year,
        "month": month,
        "is_locked": True,
        "locked_by": lock.locked_by,
        "locked_at": lock.locked_at,
    }


@router.delete("/lock/{year}/{month}")
def unlock_target(
    year: int,
    month: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    validate_month(month)

    lock = db.query(AnnualTargetLock).filter(
        AnnualTargetLock.year == year,
        AnnualTargetLock.month == month,
    ).first()

    if not lock:
        raise HTTPException(status_code=404, detail="Target lock not found")

    lock.is_locked = False
    lock.unlocked_by = admin.id
    lock.unlocked_at = datetime.utcnow()

    db.commit()

    return {"year": year, "month": month, "is_locked": False}
