
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db

from app.models import (
    AnnualPlan,
    MonthlyPlan,
    Gateway,
    GatewayWeeklyShare,
    GatewayAnnualWeeklyShare,
    WeeklyActualCashIn,
    AnnualWeeklyActualCashIn,
    GatewayAnnualWeeklyActualCashIn,
)

from app.schemas import (
    ActualCashInInput,
    AnnualActualCashInInput,
    GatewayAnnualActualCashInInput,
)

from app.services.forecast_engine import (
    build_13_week_forecast,
    build_year_weekly_forecast,
    gregorian_to_jalali,
)

from datetime import date

from app.services.cashflow_engine import (
    calculate_cashflow,
    calculate_annual_cashflow,
)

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

    plans = load_plans(db, year - 1, year + 1)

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
            "gateway_id": g.id,
            "name": g.name,
            "share_percent": float(g.share_percent),
            "settlement_days": g.settlement_days,
            "fee_percent": float(g.fee_percent),
        }
        for g in gateways
    ]


    gateway_share_records = (
        db.query(GatewayWeeklyShare)
        .filter(
            GatewayWeeklyShare.year >= year - 1,
            GatewayWeeklyShare.year <= year + 1,
        )
        .all()
    )

    gateway_monthly_shares = {
        (
            record.year,
            record.month,
            record.week_number,
            record.gateway_id,
        ): float(record.share_percent)
        for record in gateway_share_records
    }


    cashflow = calculate_cashflow(
        forecast,
        gateway_data,
        gateway_monthly_shares,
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


@router.put("/annual-actual")
def save_annual_actual_cash_in(
    payload: AnnualActualCashInInput,
    db: Session = Depends(get_db),
):
    if not 1300 <= payload.year <= 1600:
        raise HTTPException(
            400,
            "Year must be between 1300 and 1600",
        )

    valid_weeks = build_year_weekly_forecast(
        payload.year,
        {},
    )

    valid_week_starts = {
        date.fromisoformat(week["start_date"])
        for week in valid_weeks
    }

    if payload.week_start_date not in valid_week_starts:
        raise HTTPException(
            400,
            "Invalid week_start_date for the selected year",
        )

    item = (
        db.query(AnnualWeeklyActualCashIn)
        .filter(
            AnnualWeeklyActualCashIn.plan_year == payload.year,
            AnnualWeeklyActualCashIn.week_start_date
            == payload.week_start_date,
        )
        .first()
    )

    if not item:
        item = AnnualWeeklyActualCashIn(
            plan_year=payload.year,
            week_start_date=payload.week_start_date,
        )
        db.add(item)

    item.actual_amount = payload.actual_amount

    db.commit()

    return {
        "message": "Annual Actual Cash In saved",
        "year": payload.year,
        "week_start_date": payload.week_start_date,
        "actual_amount": float(item.actual_amount),
    }

@router.put("/annual-actual-by-gateway")
def save_gateway_annual_actual_cash_in(
    payload: GatewayAnnualActualCashInInput,
    db: Session = Depends(get_db),
):
    if not 1300 <= payload.year <= 1600:
        raise HTTPException(
            400,
            "Year must be between 1300 and 1600",
        )

    valid_weeks = build_year_weekly_forecast(
        payload.year,
        {},
    )

    valid_week_starts = {
        date.fromisoformat(week["start_date"])
        for week in valid_weeks
    }

    if payload.week_start_date not in valid_week_starts:
        raise HTTPException(
            400,
            "Invalid week_start_date for the selected year",
        )

    gateways = (
        db.query(Gateway)
        .filter(Gateway.active == True)
        .all()
    )

    active_gateway_ids = {
        gateway.id for gateway in gateways
    }

    submitted_gateway_ids = [
        item.gateway_id for item in payload.gateways
    ]

    if len(submitted_gateway_ids) != len(
        set(submitted_gateway_ids)
    ):
        raise HTTPException(
            400,
            "Duplicate gateway_id values are not allowed",
        )

    if set(submitted_gateway_ids) != active_gateway_ids:
        raise HTTPException(
            400,
            "Actual Cash In must be provided for every active gateway",
        )

    existing_records = (
        db.query(GatewayAnnualWeeklyActualCashIn)
        .filter(
            GatewayAnnualWeeklyActualCashIn.plan_year
            == payload.year,
            GatewayAnnualWeeklyActualCashIn.week_start_date
            == payload.week_start_date,
        )
        .all()
    )

    existing_map = {
        record.gateway_id: record
        for record in existing_records
    }

    for gateway_item in payload.gateways:
        record = existing_map.get(
            gateway_item.gateway_id
        )

        if not record:
            record = GatewayAnnualWeeklyActualCashIn(
                plan_year=payload.year,
                week_start_date=payload.week_start_date,
                gateway_id=gateway_item.gateway_id,
            )
            db.add(record)

        record.actual_amount = gateway_item.actual_amount

    db.commit()

    return {
        "message": "Gateway Annual Actual Cash In saved",
        "year": payload.year,
        "week_start_date": payload.week_start_date,
        "gateways": [
            {
                "gateway_id": item.gateway_id,
                "actual_amount": item.actual_amount,
            }
            for item in payload.gateways
        ],
        "total_actual_cash_in": sum(
            item.actual_amount
            for item in payload.gateways
        ),
    }

@router.get("/{year}")
def get_annual_cashflow_forecast(
    year: int,
    db: Session = Depends(get_db),
):
    if not 1300 <= year <= 1600:
        raise HTTPException(
            400,
            "Year must be between 1300 and 1600",
        )

    plans = load_plans(
        db,
        year - 1,
        year + 1,
    )

    forecast = build_year_weekly_forecast(
        year,
        plans,
    )

    gateways = (
        db.query(Gateway)
        .filter(Gateway.active == True)
        .all()
    )

    gateway_data = [
        {
            "gateway_id": g.id,
            "name": g.name,
            "share_percent": float(g.share_percent),
            "settlement_days": g.settlement_days,
            "fee_percent": float(g.fee_percent),
        }
        for g in gateways
    ]

    gateway_annual_share_records = (
        db.query(GatewayAnnualWeeklyShare)
        .filter(
            GatewayAnnualWeeklyShare.plan_year == year,
        )
        .all()
    )

    gateway_annual_weekly_shares = {
        (
            record.week_start_date,
            record.gateway_id,
        ): float(record.share_percent)
        for record in gateway_annual_share_records
    }


    annual = calculate_annual_cashflow(
        forecast,
        gateway_data,
        gateway_annual_weekly_shares,
        plans,
    )

    actuals = (
        db.query(AnnualWeeklyActualCashIn)
        .filter(
            AnnualWeeklyActualCashIn.plan_year == year,
        )
        .all()
    )

    actual_map = {
        row.week_start_date: float(row.actual_amount)
        for row in actuals
    }

    gateway_actuals = (
        db.query(GatewayAnnualWeeklyActualCashIn)
        .filter(
            GatewayAnnualWeeklyActualCashIn.plan_year == year,
        )
        .all()
    )

    gateway_actual_map = {}
    gateway_actual_totals = {}

    for record in gateway_actuals:
        key = (
            record.week_start_date,
            record.gateway_id,
        )

        gateway_actual_map[key] = float(
            record.actual_amount
        )

        gateway_actual_totals.setdefault(
            record.week_start_date,
            0.0,
        )

        gateway_actual_totals[
            record.week_start_date
        ] += float(record.actual_amount)

    for row in annual["weeks"]:
        week_start = date.fromisoformat(
            row["start_date"]
        )

        has_gateway_actuals = (
            week_start in gateway_actual_totals
        )

        for gateway_item in row["gateway_cash_ins"]:
            gateway_id = gateway_item["gateway_id"]

            actual_amount = gateway_actual_map.get(
                (week_start, gateway_id)
            )

            gateway_item["actual_cash_in"] = actual_amount

            gateway_item["cash_in_variance"] = (
                actual_amount - gateway_item["expected_cash_in"]
                if actual_amount is not None
                else None
            )

        if has_gateway_actuals:
            row["actual_cash_in"] = round(
                gateway_actual_totals[week_start],
                2,
            )
        else:
            row["actual_cash_in"] = actual_map.get(
                week_start,
                0.0,
            )

        row["cash_in_variance"] = (
            row["actual_cash_in"]
            - row["expected_cash_in"]
        )

    return {
        "year": year,
        "weeks": annual["weeks"],
        "carryover": annual["carryover"],
    }