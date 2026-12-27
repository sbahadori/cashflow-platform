
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import (
    AnnualPlan,
    MonthlyPlan,
    Gateway,
    WeeklyActualCashIn,
)
from app.schemas import ActualCashInInput
from app.services.forecast_engine import build_13_week_forecast
from app.services.cashflow_engine import calculate_cashflow


router = APIRouter(prefix="/cashflow", tags=["Cash Flow"])


def load_plans(db: Session, start_year: int, end_year: int):
    annuals = (
        db.query(AnnualPlan)
        .filter(
            AnnualPlan.year >= start_year,
            AnnualPlan.year <= end_year,
        )
        .all()
    )

    plans = {}

    for annual in annuals:
        for month in annual.months:
            plans[(annual.year, month.month)] = {
                "target": float(month.target),
                "achievement_rate": float(month.achievement_rate),
                "weekly_shares": [
                    float(x)
                    for x in month.weekly_shares.split(",")
                ],
            }

    return plans


@router.get("/{year}/{month}")
def get_cashflow_forecast(
    year: int,
    month: int,
    db: Session = Depends(get_db),
):
    if not 1 <= month <= 12:
        raise HTTPException(400, "Month must be between 1 and 12")

    plans = load_plans(db, year, year + 1)

    forecast = build_13_week_forecast(
        year,
        month,
        plans,
    )

    gateways = (
        db.query(Gateway)
        .filter(Gateway.active == True)
        .all()
    )

    gateway_data = [
        {
            "name": g.name,
            "share_percent": g.share_percent,
            "settlement_days": g.settlement_days,
            "fee_percent": g.fee_percent,
        }
        for g in gateways
    ]

    cashflow = calculate_cashflow(
        forecast,
        gateway_data,
    )

    actuals = (
        db.query(WeeklyActualCashIn)
        .filter(
            WeeklyActualCashIn.plan_year == year,
            WeeklyActualCashIn.plan_month == month,
        )
        .all()
    )

    actual_map = {
        row.week_number: float(row.actual_amount)
        for row in actuals
    }

    for row in cashflow:
        row["actual_cash_in"] = actual_map.get(
            row["week_number"], 0
        )
        row["cash_in_variance"] = (
            row["actual_cash_in"] - row["expected_cash_in"]
        )

    return {
        "year": year,
        "month": month,
        "weeks": cashflow,
    }


@router.put("/actual")
def save_actual_cash_in(
    payload: ActualCashInInput,
    db: Session = Depends(get_db),
):
    item = (
        db.query(WeeklyActualCashIn)
        .filter(
            WeeklyActualCashIn.plan_year == payload.year,
            WeeklyActualCashIn.plan_month == payload.month,
            WeeklyActualCashIn.week_number == payload.week_number,
        )
        .first()
    )

    if not item:
        item = WeeklyActualCashIn(
            plan_year=payload.year,
            plan_month=payload.month,
            week_number=payload.week_number,
        )
        db.add(item)

    item.actual_amount = payload.actual_amount

    db.commit()

    return {"message": "Actual Cash In saved"}
