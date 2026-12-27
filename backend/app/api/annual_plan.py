
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import AnnualPlan, MonthlyPlan
from app.schemas import AnnualPlanInput


router = APIRouter(prefix="/annual-plan", tags=["Annual Plan"])

DEFAULT_SHARES = [30, 25, 20, 25]


def parse_shares(value: str):
    return [float(x) for x in value.split(",")]


@router.get("/{year}")
def get_annual_plan(year: int, db: Session = Depends(get_db)):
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
        forecast = (
            float(item.target)
            * float(item.achievement_rate)
            / 100
        )

        months.append({
            "month": item.month,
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

    db.delete(monthly)
    db.commit()

    return {"message": "Monthly plan deleted"}
