
from datetime import date, timedelta
from typing import Dict, List, Tuple

import jdatetime


DEFAULT_WEEKLY_SHARES = [30.0, 25.0, 20.0, 25.0]


def validate_shares(shares: List[float]) -> List[float]:
    if len(shares) != 4:
        raise ValueError("Exactly four weekly shares are required.")

    if any(value < 0 for value in shares):
        raise ValueError("Weekly shares cannot be negative.")

    if abs(sum(shares) - 100.0) > 0.01:
        raise ValueError("Weekly shares must sum to 100.")

    return shares


def gregorian_to_jalali(value: date):
    return jdatetime.date.fromgregorian(date=value)


def jalali_to_gregorian(year: int, month: int, day: int) -> date:
    return jdatetime.date(year, month, day).togregorian()


def jalali_month_days(year: int, month: int) -> int:
    if month <= 6:
        return 31
    if month <= 11:
        return 30

    return 30 if jdatetime.date(year, 1, 1).isleap() else 29


def month_forecast(target: float, achievement_rate: float) -> float:
    return float(target) * float(achievement_rate) / 100.0


def get_month_plan(
    plans: Dict[Tuple[int, int], dict],
    year: int,
    month: int,
):
    plan = plans.get((year, month))

    if plan is None:
        return {
            "target": 0.0,
            "achievement_rate": 100.0,
            "weekly_shares": DEFAULT_WEEKLY_SHARES,
        }

    shares = plan.get("weekly_shares") or DEFAULT_WEEKLY_SHARES
    shares = validate_shares(shares)

    return {
        "target": float(plan["target"]),
        "achievement_rate": float(plan["achievement_rate"]),
        "weekly_shares": shares,
    }


def daily_forecast(
    current_date: date,
    plans: Dict[Tuple[int, int], dict],
) -> float:
    jalali = gregorian_to_jalali(current_date)

    plan = get_month_plan(
        plans,
        jalali.year,
        jalali.month,
    )

    monthly_total = month_forecast(
        plan["target"],
        plan["achievement_rate"],
    )

    week_index = min((jalali.day - 1) // 7, 3)
    share = plan["weekly_shares"][week_index] / 100.0

    month_days = jalali_month_days(
        jalali.year,
        jalali.month,
    )

    week_start = week_index * 7 + 1
    week_end = min(week_start + 6, month_days)
    days_in_week = week_end - week_start + 1

    return monthly_total * share / days_in_week


def build_13_week_forecast(
    jalali_year: int,
    jalali_month: int,
    plans: Dict[Tuple[int, int], dict],
) -> List[dict]:

    start_date = jalali_to_gregorian(
        jalali_year,
        jalali_month,
        1,
    )

    result = []

    for week_number in range(1, 14):
        week_start = start_date + timedelta(
            days=(week_number - 1) * 7
        )

        week_end = week_start + timedelta(days=6)

        daily_sales = []
        weekly_total = 0.0

        for day_offset in range(7):
            current_day = week_start + timedelta(days=day_offset)

            amount = daily_forecast(
                current_day,
                plans,
            )

            daily_sales.append({
                "date": current_day.isoformat(),
                "amount": round(amount, 2),
            })

            weekly_total += amount

        result.append({
            "week_number": week_number,
            "start_date": week_start.isoformat(),
            "end_date": week_end.isoformat(),
            "forecast_sales": round(weekly_total, 2),
            "daily_sales": daily_sales,
        })

    return result
