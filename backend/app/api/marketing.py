
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.models import MarketingMedium, MarketingWeeklyBudget
from app.schemas import MarketingMediumInput, MarketingBudgetInput


router = APIRouter(prefix="/marketing", tags=["Marketing Budget"])


DEFAULT_MEDIA = [
    "Takhfifhot",
    "Offerto",
    "Off Channel",
    "affiliate Commission",
    "Creative",
    "Social ads",
    "SMS",
    "Torob",
    "Snappay ads",
    "SnappPay Voucher cost",
    "Gads",
    "Seo",
    "DigiPay Voucher Cost",
    "Prize",
    "Game",
    "Design",
]


@router.post("/initialize")
def initialize_media(db: Session = Depends(get_db)):
    for name in DEFAULT_MEDIA:
        exists = (
            db.query(MarketingMedium)
            .filter(MarketingMedium.name == name)
            .first()
        )

        if not exists:
            db.add(MarketingMedium(name=name))

    db.commit()

    return {"message": "Default marketing media initialized"}


@router.get("/media")
def list_media(db: Session = Depends(get_db)):
    return (
        db.query(MarketingMedium)
        .filter(MarketingMedium.active == True)
        .order_by(MarketingMedium.name)
        .all()
    )


@router.post("/media")
def add_medium(
    payload: MarketingMediumInput,
    db: Session = Depends(get_db),
):
    exists = (
        db.query(MarketingMedium)
        .filter(MarketingMedium.name == payload.name)
        .first()
    )

    if exists:
        raise HTTPException(409, "Medium already exists")

    item = MarketingMedium(name=payload.name)
    db.add(item)
    db.commit()
    db.refresh(item)

    return item


@router.put("/media/{medium_id}")
def rename_medium(
    medium_id: int,
    payload: MarketingMediumInput,
    db: Session = Depends(get_db),
):
    item = db.query(MarketingMedium).filter(
        MarketingMedium.id == medium_id
    ).first()

    if not item:
        raise HTTPException(404, "Medium not found")

    item.name = payload.name
    db.commit()

    return item


@router.delete("/media/{medium_id}")
def delete_medium(
    medium_id: int,
    db: Session = Depends(get_db),
):
    item = db.query(MarketingMedium).filter(
        MarketingMedium.id == medium_id
    ).first()

    if not item:
        raise HTTPException(404, "Medium not found")

    item.active = False
    db.commit()

    return {"message": "Medium deactivated"}


@router.put("/budget")
def save_budget(
    payload: MarketingBudgetInput,
    db: Session = Depends(get_db),
):
    item = (
        db.query(MarketingWeeklyBudget)
        .filter(
            MarketingWeeklyBudget.year == payload.year,
            MarketingWeeklyBudget.month == payload.month,
            MarketingWeeklyBudget.medium_id == payload.medium_id,
            MarketingWeeklyBudget.week_number == payload.week_number,
        )
        .first()
    )

    if not item:
        item = MarketingWeeklyBudget(
            year=payload.year,
            month=payload.month,
            medium_id=payload.medium_id,
            week_number=payload.week_number,
        )
        db.add(item)

    item.approved_budget = payload.approved_budget
    item.actual_spend = payload.actual_spend

    db.commit()

    return {"message": "Marketing budget saved"}


@router.get("/{year}/{month}")
def get_marketing_budget(
    year: int,
    month: int,
    db: Session = Depends(get_db),
):
    rows = (
        db.query(MarketingWeeklyBudget)
        .join(MarketingMedium)
        .filter(
            MarketingWeeklyBudget.year == year,
            MarketingWeeklyBudget.month == month,
            MarketingMedium.active == True,
        )
        .order_by(MarketingMedium.name,
                  MarketingWeeklyBudget.week_number)
        .all()
    )

    result = []

    for row in rows:
        result.append({
            "medium_id": row.medium_id,
            "medium": row.medium.name,
            "week_number": row.week_number,
            "approved_budget": float(row.approved_budget),
            "actual_spend": float(row.actual_spend),
            "remaining_budget": (
                float(row.approved_budget)
                - float(row.actual_spend)
            ),
        })

    total_budget = sum(x["approved_budget"] for x in result)
    total_actual = sum(x["actual_spend"] for x in result)

    return {
        "year": year,
        "month": month,
        "items": result,
        "summary": {
            "total_budget": total_budget,
            "total_actual": total_actual,
            "remaining_budget": total_budget - total_actual,
            "consumption_percent": (
                total_actual / total_budget * 100
                if total_budget else 0
            ),
        },
    }



from fastapi.responses import Response
from app.services.reporting import marketing_report, export_csv, export_excel


@router.get("/{year}/{month}/export/csv")
def export_marketing_csv(
    year: int,
    month: int,
    db: Session = Depends(get_db),
):
    rows = (
        db.query(MarketingWeeklyBudget)
        .join(MarketingMedium)
        .filter(
            MarketingWeeklyBudget.year == year,
            MarketingWeeklyBudget.month == month,
        )
        .order_by(
            MarketingMedium.name,
            MarketingWeeklyBudget.week_number,
        )
        .all()
    )

    data = [
        {
            "medium": row.medium.name,
            "week_number": row.week_number,
            "approved_budget": float(row.approved_budget),
            "actual_spend": float(row.actual_spend),
        }
        for row in rows
    ]

    df = marketing_report(data)

    return Response(
        content=export_csv(df),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition":
                f"attachment; filename=marketing_{year}_{month}.csv"
        },
    )


@router.get("/{year}/{month}/export/excel")
def export_marketing_excel(
    year: int,
    month: int,
    db: Session = Depends(get_db),
):
    rows = (
        db.query(MarketingWeeklyBudget)
        .join(MarketingMedium)
        .filter(
            MarketingWeeklyBudget.year == year,
            MarketingWeeklyBudget.month == month,
        )
        .order_by(
            MarketingMedium.name,
            MarketingWeeklyBudget.week_number,
        )
        .all()
    )

    data = [
        {
            "medium": row.medium.name,
            "week_number": row.week_number,
            "approved_budget": float(row.approved_budget),
            "actual_spend": float(row.actual_spend),
        }
        for row in rows
    ]

    df = marketing_report(data)

    return Response(
        content=export_excel(df),
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition":
                f"attachment; filename=marketing_{year}_{month}.xlsx"
        },
    )

