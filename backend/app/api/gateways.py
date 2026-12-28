

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from datetime import date, timedelta

from app.models import (
    Gateway,
    GatewayWeeklyShare,
    GatewayAnnualWeeklyShare,
)

from app.schemas import (
    GatewayInput,
    GatewayMonthlySharesInput,
    GatewayAnnualWeeklySharesInput,
)

from app.services.forecast_engine import (
    build_year_weekly_forecast,
    jalali_to_gregorian,
)


router = APIRouter(prefix="/gateways", tags=["Gateways"])


@router.get("")
def list_gateways(db: Session = Depends(get_db)):
    items = (
        db.query(Gateway)
        .filter(Gateway.active == True)
        .order_by(Gateway.id)
        .all()
    )

    return [
        {
            "id": item.id,
            "name": item.name,
            "share_percent": item.share_percent,
            "settlement_days": item.settlement_days,
            "fee_percent": item.fee_percent,
            "active": item.active,
        }
        for item in items
    ]


@router.get("/shares/{year}/{month}")
def get_gateway_monthly_shares(
    year: int,
    month: int,
    db: Session = Depends(get_db),
):
    if not 1300 <= year <= 1600:
        raise HTTPException(400, "Invalid year")

    if not 1 <= month <= 12:
        raise HTTPException(400, "Invalid month")

    gateways = (
        db.query(Gateway)
        .filter(Gateway.active == True)
        .order_by(Gateway.id)
        .all()
    )

    monthly_shares = (
        db.query(GatewayWeeklyShare)
        .filter(
            GatewayWeeklyShare.year == year,
            GatewayWeeklyShare.month == month,
        )
        .all()
    )

    custom_map = {
        (item.gateway_id, item.week_number): float(item.share_percent)
        for item in monthly_shares
    }

    result = []

    for gateway in gateways:
        weekly_shares = [
            custom_map.get(
                (gateway.id, week_number),
                float(gateway.share_percent),
            )
            for week_number in range(1, 5)
        ]

        result.append({
            "gateway_id": gateway.id,
            "name": gateway.name,
            "default_share_percent": float(gateway.share_percent),
            "weekly_shares": weekly_shares,
            "settlement_days": gateway.settlement_days,
            "fee_percent": gateway.fee_percent,
        })

    return {
        "year": year,
        "month": month,
        "is_custom": bool(monthly_shares),
        "gateways": result,
    }


@router.put("/shares")
def save_gateway_monthly_shares(
    payload: GatewayMonthlySharesInput,
    db: Session = Depends(get_db),
):
    active_gateways = (
        db.query(Gateway)
        .filter(Gateway.active == True)
        .all()
    )

    active_ids = {gateway.id for gateway in active_gateways}
    submitted_list = [
        item.gateway_id for item in payload.gateways
    ]

    submitted_ids = set(submitted_list)

    if (
        len(submitted_list) != len(submitted_ids)
        or submitted_ids != active_ids
    ):
        raise HTTPException(
            400,
            "All active gateways must be included exactly once",
        )

    for week_index in range(4):
        total = sum(
            item.weekly_shares[week_index]
            for item in payload.gateways
        )

        if any(
            value < 0 or value > 100
            for item in payload.gateways
            for value in item.weekly_shares
        ):
            raise HTTPException(
                400,
                "Gateway shares must be between 0 and 100",
            )

        if abs(total - 100) > 0.01:
            raise HTTPException(
                400,
                f"Week {week_index + 1} shares must total 100",
            )

    try:

        (
            db.query(GatewayWeeklyShare)
            .filter(
                GatewayWeeklyShare.year == payload.year,
                GatewayWeeklyShare.month == payload.month,
                ~GatewayWeeklyShare.gateway_id.in_(active_ids),
            )
            .delete(synchronize_session=False)
        )

        for item in payload.gateways:
            for week_index, share in enumerate(
                item.weekly_shares,
                start=1,
            ):
                record = (
                    db.query(GatewayWeeklyShare)
                    .filter(
                        GatewayWeeklyShare.year == payload.year,
                        GatewayWeeklyShare.month == payload.month,
                        GatewayWeeklyShare.week_number == week_index,
                        GatewayWeeklyShare.gateway_id == item.gateway_id,
                    )
                    .first()
                )

                if record is None:
                    record = GatewayWeeklyShare(
                        year=payload.year,
                        month=payload.month,
                        week_number=week_index,
                        gateway_id=item.gateway_id,
                        share_percent=share,
                    )
                    db.add(record)
                else:
                    record.share_percent = share

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Monthly gateway shares saved",
        "year": payload.year,
        "month": payload.month,
    }

@router.get("/annual-shares/{year}/{month}")
def get_gateway_annual_weekly_shares(
    year: int,
    month: int,
    db: Session = Depends(get_db),
):
    if not 1300 <= year <= 1600:
        raise HTTPException(400, "Invalid year")

    if not 1 <= month <= 12:
        raise HTTPException(400, "Invalid month")

    month_start = jalali_to_gregorian(year, month, 1)

    if month == 12:
        next_month_start = jalali_to_gregorian(year + 1, 1, 1)
    else:
        next_month_start = jalali_to_gregorian(year, month + 1, 1)

    all_weeks = build_year_weekly_forecast(year, {})

    month_weeks = [
        week
        for week in all_weeks
        if (
            date.fromisoformat(week["start_date"]) < next_month_start
            and date.fromisoformat(week["end_date"]) >= month_start
        )
    ]

    gateways = (
        db.query(Gateway)
        .filter(Gateway.active == True)
        .order_by(Gateway.id)
        .all()
    )

    records = (
        db.query(GatewayAnnualWeeklyShare)
        .filter(
            GatewayAnnualWeeklyShare.plan_year == year,
            GatewayAnnualWeeklyShare.week_start_date.in_([
                date.fromisoformat(week["start_date"])
                for week in month_weeks
            ]),
        )
        .all()
    )

    share_map = {
        (record.week_start_date, record.gateway_id):
            float(record.share_percent)
        for record in records
    }

    result_weeks = []

    for week in month_weeks:
        week_start = date.fromisoformat(week["start_date"])

        result_weeks.append({
            "week_number": week["week_number"],
            "week_start_date": week["start_date"],
            "week_end_date": week["end_date"],
            "gateways": [
                {
                    "gateway_id": gateway.id,
                    "name": gateway.name,
                    "share_percent": share_map.get(
                        (week_start, gateway.id),
                        float(gateway.share_percent),
                    ),
                    "is_custom": (
                        (week_start, gateway.id) in share_map
                    ),
                }
                for gateway in gateways
            ],
        })

    return {
        "year": year,
        "month": month,
        "weeks": result_weeks,
    }
    

@router.put("/annual-shares")
def save_gateway_annual_weekly_shares(
    payload: GatewayAnnualWeeklySharesInput,
    db: Session = Depends(get_db),
):
    if not 1300 <= payload.year <= 1600:
        raise HTTPException(400, "Invalid year")

    if not 1 <= payload.month <= 12:
        raise HTTPException(400, "Invalid month")

    # Calculate the selected Jalali month's Gregorian boundaries.
    month_start = jalali_to_gregorian(
        payload.year,
        payload.month,
        1,
    )

    if payload.month == 12:
        next_month_start = jalali_to_gregorian(
            payload.year + 1,
            1,
            1,
        )
    else:
        next_month_start = jalali_to_gregorian(
            payload.year,
            payload.month + 1,
            1,
        )

    # Get valid annual week start dates.
    all_weeks = build_year_weekly_forecast(payload.year, {})

    valid_weeks = {
        date.fromisoformat(week["start_date"]):
        date.fromisoformat(week["end_date"])
        for week in all_weeks
    }

    submitted_dates = [
        item.week_start_date
        for item in payload.weeks
    ]

    if len(submitted_dates) != len(set(submitted_dates)):
        raise HTTPException(
            400,
            "Duplicate week_start_date values are not allowed",
        )

    # Validate that every submitted week exists and overlaps the selected month.
    for week in payload.weeks:
        week_start = week.week_start_date

        if week_start not in valid_weeks:
            raise HTTPException(
                400,
                f"Invalid week_start_date: {week_start}",
            )

        week_end = valid_weeks[week_start]

        if not (
            week_start < next_month_start
            and week_end >= month_start
        ):
            raise HTTPException(
                400,
                f"Week {week_start} does not belong to selected month",
            )

    active_gateways = (
        db.query(Gateway)
        .filter(Gateway.active == True)
        .order_by(Gateway.id)
        .all()
    )

    active_ids = {
        gateway.id
        for gateway in active_gateways
    }

    if not active_ids:
        raise HTTPException(
            400,
            "No active gateways found",
        )

    # Validate every submitted week independently.
    for week in payload.weeks:
        submitted_gateway_ids = [
            item.gateway_id
            for item in week.gateways
        ]

        submitted_ids = set(submitted_gateway_ids)

        if (
            len(submitted_gateway_ids) != len(submitted_ids)
            or submitted_ids != active_ids
        ):
            raise HTTPException(
                400,
                f"All active gateways must be included exactly once "
                f"for week {week.week_start_date}",
            )

        if any(
            item.share_percent < 0 or item.share_percent > 100
            for item in week.gateways
        ):
            raise HTTPException(
                400,
                f"Gateway shares must be between 0 and 100 "
                f"for week {week.week_start_date}",
            )

        total = sum(
            item.share_percent
            for item in week.gateways
        )

        if abs(total - 100) > 0.01:
            raise HTTPException(
                400,
                f"Shares must total 100 for week {week.week_start_date}",
            )

    try:
        # Upsert only submitted weeks. Never delete other weeks.
        for week in payload.weeks:
            for gateway_share in week.gateways:

                record = (
                    db.query(GatewayAnnualWeeklyShare)
                    .filter(
                        GatewayAnnualWeeklyShare.plan_year == payload.year,
                        GatewayAnnualWeeklyShare.week_start_date
                        == week.week_start_date,
                        GatewayAnnualWeeklyShare.gateway_id
                        == gateway_share.gateway_id,
                    )
                    .first()
                )

                if record is None:
                    record = GatewayAnnualWeeklyShare(
                        plan_year=payload.year,
                        week_start_date=week.week_start_date,
                        gateway_id=gateway_share.gateway_id,
                        share_percent=gateway_share.share_percent,
                    )
                    db.add(record)
                else:
                    record.share_percent = gateway_share.share_percent

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Annual weekly gateway shares saved",
        "year": payload.year,
        "month": payload.month,
        "saved_weeks": len(payload.weeks),
        "week_start_dates": [
            week.week_start_date.isoformat()
            for week in payload.weeks
        ],
    }


@router.post("")
def create_gateway(
    payload: GatewayInput,
    db: Session = Depends(get_db),
):
    existing = (
        db.query(Gateway)
        .filter(Gateway.name == payload.name)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Gateway name already exists",
        )

    item = Gateway(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)

    return item


@router.put("/{gateway_id}")
def update_gateway(
    gateway_id: int,
    payload: GatewayInput,
    db: Session = Depends(get_db),
):
    item = db.query(Gateway).filter(
        Gateway.id == gateway_id
    ).first()

    if not item:
        raise HTTPException(404, "Gateway not found")

    for key, value in payload.model_dump().items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)

    return item


@router.delete("/{gateway_id}")
def delete_gateway(
    gateway_id: int,
    db: Session = Depends(get_db),
):
    item = db.query(Gateway).filter(
        Gateway.id == gateway_id
    ).first()

    if not item:
        raise HTTPException(404, "Gateway not found")

    item.active = False
    db.commit()

    return {"message": "Gateway deactivated"}
