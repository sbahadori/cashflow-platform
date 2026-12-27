
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Gateway
from app.schemas import GatewayInput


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
