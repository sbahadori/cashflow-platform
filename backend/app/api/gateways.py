

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Gateway, GatewayWeeklyShare
from app.schemas import (
    GatewayInput,
    GatewayMonthlySharesInput,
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
