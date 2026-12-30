from datetime import datetime
import pandas as pd

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.models import MarketingMedium, MarketingWeeklyBudget, MarketingAuditLog, MarketingMonthLock, MarketingMediumExclusion
from app.api.auth import get_current_user, get_admin_user
from app.models import User
from app.schemas import (
    MarketingMediumInput,
    MarketingBudgetInput,
    MarketingApprovedBudgetInput,
    MarketingActualSpendInput,
)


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


@router.put("/budget/approved")
def save_approved_budget(
    payload: MarketingApprovedBudgetInput,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    lock = db.query(MarketingMonthLock).filter(
        MarketingMonthLock.year == payload.year,
        MarketingMonthLock.month == payload.month,
    ).first()

    if lock and lock.is_locked and user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="This month's approved budget is locked. Admin access required.",
        )

    item = db.query(MarketingWeeklyBudget).filter(
        MarketingWeeklyBudget.year == payload.year,
        MarketingWeeklyBudget.month == payload.month,
        MarketingWeeklyBudget.medium_id == payload.medium_id,
        MarketingWeeklyBudget.week_number == payload.week_number,
    ).first()

    if not item:
        item = MarketingWeeklyBudget(
            year=payload.year,
            month=payload.month,
            medium_id=payload.medium_id,
            week_number=payload.week_number,
        )
        db.add(item)

    old_value = str(item.approved_budget if item.approved_budget is not None else 0)
    item.approved_budget = payload.approved_budget

    db.add(MarketingAuditLog(
        user_id=user.id,
        action="approved_budget_updated",
        year=payload.year,
        month=payload.month,
        medium_id=payload.medium_id,
        week_number=payload.week_number,
        field_name="approved_budget",
        old_value=old_value,
        new_value=str(payload.approved_budget),
    ))

    db.commit()

    return {"message": "Approved budget saved"}

@router.put("/budget/actual")
def save_actual_spend(
    payload: MarketingActualSpendInput,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    item = db.query(MarketingWeeklyBudget).filter(
        MarketingWeeklyBudget.year == payload.year,
        MarketingWeeklyBudget.month == payload.month,
        MarketingWeeklyBudget.medium_id == payload.medium_id,
        MarketingWeeklyBudget.week_number == payload.week_number,
    ).first()

    if not item:
        item = MarketingWeeklyBudget(
            year=payload.year,
            month=payload.month,
            medium_id=payload.medium_id,
            week_number=payload.week_number,
        )
        db.add(item)

    old_value = str(item.actual_spend if item.actual_spend is not None else 0)
    item.actual_spend = payload.actual_spend

    db.add(MarketingAuditLog(
        user_id=user.id,
        action="actual_spend_updated",
        year=payload.year,
        month=payload.month,
        medium_id=payload.medium_id,
        week_number=payload.week_number,
        field_name="actual_spend",
        old_value=old_value,
        new_value=str(payload.actual_spend),
    ))

    db.commit()

    return {"message": "Actual spend saved"}

@router.get("/lock/{year}/{month}")
def get_month_lock(
    year: int,
    month: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if month < 1 or month > 12:
        raise HTTPException(400, "Invalid month")

    lock = db.query(MarketingMonthLock).filter(
        MarketingMonthLock.year == year,
        MarketingMonthLock.month == month,
    ).first()

    return {
        "year": year,
        "month": month,
        "is_locked": lock.is_locked if lock else False,
        "locked_by": lock.locked_by if lock else None,
        "locked_at": lock.locked_at.isoformat() if lock and lock.locked_at else None,
        "unlocked_by": lock.unlocked_by if lock else None,
        "unlocked_at": lock.unlocked_at.isoformat() if lock and lock.unlocked_at else None,
    }


@router.put("/lock/{year}/{month}")
def lock_month(
    year: int,
    month: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    if month < 1 or month > 12:
        raise HTTPException(400, "Invalid month")

    lock = db.query(MarketingMonthLock).filter(
        MarketingMonthLock.year == year,
        MarketingMonthLock.month == month,
    ).first()

    if lock and lock.is_locked:
        return {"message": "Month is already locked", "is_locked": True}

    if not lock:
        lock = MarketingMonthLock(year=year, month=month)
        db.add(lock)

    now = datetime.utcnow()
    lock.is_locked = True
    lock.locked_by = admin.id
    lock.locked_at = now

    db.add(MarketingAuditLog(
        user_id=admin.id,
        action="marketing_month_locked",
        year=year,
        month=month,
        details=f"Month locked by admin {admin.username}",
    ))

    db.commit()

    return {
        "message": "Marketing month locked",
        "is_locked": True,
        "locked_at": now.isoformat(),
    }


@router.delete("/lock/{year}/{month}")
def unlock_month(
    year: int,
    month: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    if month < 1 or month > 12:
        raise HTTPException(400, "Invalid month")

    lock = db.query(MarketingMonthLock).filter(
        MarketingMonthLock.year == year,
        MarketingMonthLock.month == month,
    ).first()

    if not lock or not lock.is_locked:
        return {"message": "Month is already unlocked", "is_locked": False}

    now = datetime.utcnow()
    lock.is_locked = False
    lock.unlocked_by = admin.id
    lock.unlocked_at = now

    db.add(MarketingAuditLog(
        user_id=admin.id,
        action="marketing_month_unlocked",
        year=year,
        month=month,
        details=f"Month unlocked by admin {admin.username}",
    ))

    db.commit()

    return {
        "message": "Marketing month unlocked",
        "is_locked": False,
        "unlocked_at": now.isoformat(),
    }
@router.put("/media/{medium_id}/exclusion/{year}/{month}")
def exclude_marketing_medium(
    medium_id: int,
    year: int,
    month: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    if month < 1 or month > 12:
        raise HTTPException(400, "Invalid month")

    medium = db.query(MarketingMedium).filter(
        MarketingMedium.id == medium_id,
        MarketingMedium.active == True,
    ).first()

    if not medium:
        raise HTTPException(404, "Marketing medium not found")

    existing = db.query(MarketingMediumExclusion).filter(
        MarketingMediumExclusion.year == year,
        MarketingMediumExclusion.month == month,
        MarketingMediumExclusion.medium_id == medium_id,
    ).first()

    if existing:
        return {"message": "Medium already excluded from this month"}

    exclusion = MarketingMediumExclusion(
        year=year,
        month=month,
        medium_id=medium_id,
        excluded_by=admin.id,
        excluded_at=datetime.utcnow(),
    )
    db.add(exclusion)

    db.add(MarketingAuditLog(
        user_id=admin.id,
        action="medium_excluded_from_month",
        year=year,
        month=month,
        medium_id=medium_id,
        field_name="excluded",
        old_value="false",
        new_value="true",
    ))

    db.commit()

    return {"message": "Medium excluded from this month"}


@router.delete("/media/{medium_id}/exclusion/{year}/{month}")
def restore_marketing_medium(
    medium_id: int,
    year: int,
    month: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    if month < 1 or month > 12:
        raise HTTPException(400, "Invalid month")

    exclusion = db.query(MarketingMediumExclusion).filter(
        MarketingMediumExclusion.year == year,
        MarketingMediumExclusion.month == month,
        MarketingMediumExclusion.medium_id == medium_id,
    ).first()

    if not exclusion:
        raise HTTPException(404, "Medium exclusion not found")

    db.delete(exclusion)

    db.add(MarketingAuditLog(
        user_id=admin.id,
        action="medium_restored_to_month",
        year=year,
        month=month,
        medium_id=medium_id,
        field_name="excluded",
        old_value="true",
        new_value="false",
    ))

    db.commit()

    return {"message": "Medium restored to this month"}

@router.get("/{year}/{month}")
def get_marketing_budget(
    year: int,
    month: int,
    db: Session = Depends(get_db),
):
    if month < 1 or month > 12:
        raise HTTPException(400, "Invalid month")

    excluded_medium_ids = {
        row.medium_id
        for row in db.query(MarketingMediumExclusion).filter(
            MarketingMediumExclusion.year == year,
            MarketingMediumExclusion.month == month,
        ).all()
    }

    rows = (
        db.query(MarketingWeeklyBudget)
        .join(MarketingMedium)
        .filter(
            MarketingWeeklyBudget.year == year,
            MarketingWeeklyBudget.month == month,
            MarketingMedium.active == True,
            MarketingWeeklyBudget.medium_id.notin_(excluded_medium_ids),
        )
        .order_by(
            MarketingMedium.name,
            MarketingWeeklyBudget.week_number,
        )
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
        "excluded_medium_ids": sorted(excluded_medium_ids),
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







@router.get("/audit/{year}/{month}")
def get_marketing_audit_logs(
    year: int,
    month: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    if month < 1 or month > 12:
        raise HTTPException(400, "Invalid month")

    logs = (
        db.query(MarketingAuditLog)
        .filter(
            MarketingAuditLog.year == year,
            MarketingAuditLog.month == month,
        )
        .order_by(MarketingAuditLog.created_at.desc())
        .limit(500)
        .all()
    )

    return [
        {
            "id": log.id,
            "username": log.user.username if log.user else None,
            "action": log.action,
            "year": log.year,
            "month": log.month,
            "medium": log.medium.name if log.medium else None,
            "week_number": log.week_number,
            "field_name": log.field_name,
            "old_value": log.old_value,
            "new_value": log.new_value,
            "details": log.details,
            "created_at": (
                log.created_at.isoformat()
                if log.created_at else None
            ),
        }
        for log in logs
    ]



def read_marketing_import_file(file: UploadFile):
    try:
        df = pd.read_excel(file.file, engine="openpyxl")
    except Exception:
        raise HTTPException(400, "Invalid Excel file")

    required_columns = {"medium", "week_number", "amount"}
    if not required_columns.issubset(set(df.columns)):
        raise HTTPException(
            400,
            "Excel columns must be: medium, week_number, amount",
        )

    if df.empty:
        raise HTTPException(400, "Excel file contains no rows")

    if df[list(required_columns)].isnull().any().any():
        raise HTTPException(400, "Excel contains empty required values")

    rows = []
    seen = set()

    for index, row in df.iterrows():
        medium_name = str(row["medium"]).strip()

        try:
            week_number = int(row["week_number"])
            amount = float(row["amount"])
        except (ValueError, TypeError, OverflowError):
            raise HTTPException(
                400,
                f"Invalid week_number or amount at Excel row {index + 2}",
            )

        if not medium_name or medium_name.lower() == "nan":
            raise HTTPException(
                400,
                f"Invalid medium at Excel row {index + 2}",
            )

        if week_number < 1 or week_number > 4:
            raise HTTPException(
                400,
                f"week_number must be between 1 and 4 at row {index + 2}",
            )

        if not pd.notna(amount) or amount < 0:
            raise HTTPException(
                400,
                f"amount must be non-negative at row {index + 2}",
            )

        key = (medium_name.casefold(), week_number)
        if key in seen:
            raise HTTPException(
                400,
                f"Duplicate medium/week at Excel row {index + 2}",
            )
        seen.add(key)

        rows.append({
            "medium_name": medium_name,
            "week_number": week_number,
            "amount": amount,
        })

    return rows


@router.post("/import/approved/{year}/{month}")
def import_approved_budget(
    year: int,
    month: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if month < 1 or month > 12:
        raise HTTPException(400, "Invalid month")

    month_lock = db.query(MarketingMonthLock).filter(
        MarketingMonthLock.year == year,
        MarketingMonthLock.month == month,
    ).first()

    if month_lock and month_lock.is_locked and user.role != "admin":
        raise HTTPException(
            403,
            "This month's approved budget is locked. Admin access required.",
        )

    rows = read_marketing_import_file(file)

    media = {
        medium.name.casefold(): medium
        for medium in db.query(MarketingMedium).filter(
            MarketingMedium.active == True
        ).all()
    }

    for row in rows:
        if row["medium_name"].casefold() not in media:
            raise HTTPException(
                400,
                f"Unknown or inactive medium: {row['medium_name']}",
            )

    try:
        for row in rows:
            medium = media[row["medium_name"].casefold()]

            item = db.query(MarketingWeeklyBudget).filter(
                MarketingWeeklyBudget.year == year,
                MarketingWeeklyBudget.month == month,
                MarketingWeeklyBudget.medium_id == medium.id,
                MarketingWeeklyBudget.week_number == row["week_number"],
            ).first()

            if not item:
                item = MarketingWeeklyBudget(
                    year=year,
                    month=month,
                    medium_id=medium.id,
                    week_number=row["week_number"],
                )
                db.add(item)

            old_value = str(item.approved_budget if item.approved_budget is not None else 0)
            item.approved_budget = row["amount"]

            db.add(MarketingAuditLog(
                user_id=user.id,
                action="approved_budget_imported",
                year=year,
                month=month,
                medium_id=medium.id,
                week_number=row["week_number"],
                field_name="approved_budget",
                old_value=old_value,
                new_value=str(row["amount"]),
                details=f"Imported from {file.filename}",
            ))

        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "message": "Approved budget imported",
        "imported_rows": len(rows),
    }


@router.post("/import/actual/{year}/{month}")
def import_actual_spend(
    year: int,
    month: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if month < 1 or month > 12:
        raise HTTPException(400, "Invalid month")

    rows = read_marketing_import_file(file)

    media = {
        medium.name.casefold(): medium
        for medium in db.query(MarketingMedium).filter(
            MarketingMedium.active == True
        ).all()
    }

    for row in rows:
        if row["medium_name"].casefold() not in media:
            raise HTTPException(
                400,
                f"Unknown or inactive medium: {row['medium_name']}",
            )

    try:
        for row in rows:
            medium = media[row["medium_name"].casefold()]

            item = db.query(MarketingWeeklyBudget).filter(
                MarketingWeeklyBudget.year == year,
                MarketingWeeklyBudget.month == month,
                MarketingWeeklyBudget.medium_id == medium.id,
                MarketingWeeklyBudget.week_number == row["week_number"],
            ).first()

            if not item:
                item = MarketingWeeklyBudget(
                    year=year,
                    month=month,
                    medium_id=medium.id,
                    week_number=row["week_number"],
                )
                db.add(item)

            old_value = str(item.actual_spend if item.actual_spend is not None else 0)
            item.actual_spend = row["amount"]

            db.add(MarketingAuditLog(
                user_id=user.id,
                action="actual_spend_imported",
                year=year,
                month=month,
                medium_id=medium.id,
                week_number=row["week_number"],
                field_name="actual_spend",
                old_value=old_value,
                new_value=str(row["amount"]),
                details=f"Imported from {file.filename}",
            ))

        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "message": "Actual spend imported",
        "imported_rows": len(rows),
    }
