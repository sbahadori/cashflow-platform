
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


def format_jalali(value: date) -> str:
    jalali = gregorian_to_jalali(value)
    return f"{jalali.year:04d}/{jalali.month:02d}/{jalali.day:02d}"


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


def daily_forecast(current_date, plans):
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

    shares = plan["weekly_shares"]

    # First Saturday of the calendar week containing day 1
    first_day = jalali_to_gregorian(
        jalali.year,
        jalali.month,
        1,
    )

    days_since_saturday = (first_day.weekday() - 5) % 7

    first_week_start = first_day - timedelta(
        days=days_since_saturday
    )

    # Calendar week number of the current date
    week_index = (
        (current_date - first_week_start).days // 7
    )

    month_end = jalali_to_gregorian(
        jalali.year,
        jalali.month,
        jalali_month_days(jalali.year, jalali.month),
    )

    if week_index < 3:
        bucket_start = first_week_start + timedelta(
            days=week_index * 7
        )

        bucket_end = min(
            bucket_start + timedelta(days=6),
            month_end,
        )

        bucket_start = max(bucket_start, first_day)

        share = shares[week_index]

    else:
        # Week 4 share includes all remaining days of the month
        bucket_start = first_week_start + timedelta(days=21)
        bucket_end = month_end

        share = shares[3]

    days_in_bucket = (
        bucket_end - bucket_start
    ).days + 1

    return (
        monthly_total
        * share
        / 100
        / days_in_bucket
    )

def build_13_week_forecast(
    jalali_year: int,
    jalali_month: int,
    plans: Dict[Tuple[int, int], dict],
) -> List[dict]:

    if not 1 <= jalali_month <= 12:
        raise ValueError("Jalali month must be between 1 and 12.")

    first_day_of_month = jalali_to_gregorian(
        jalali_year,
        jalali_month,
        1,
    )

    # Python weekday: Monday=0 ... Saturday=5 ... Sunday=6.
    # Move backward to the Saturday of the week containing day 1.
    days_since_saturday = (
        first_day_of_month.weekday() - 5
    ) % 7

    start_date = first_day_of_month - timedelta(
        days=days_since_saturday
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
            current_day = week_start + timedelta(
                days=day_offset
            )

            amount = round(
                daily_forecast(current_day, plans),
                2,
            )

            daily_sales.append({
                "date": current_day.isoformat(),
                "jalali_date": format_jalali(current_day),
                "amount": amount,
            })

            weekly_total += amount

        result.append({
            "week_number": week_number,
            "start_date": week_start.isoformat(),
            "end_date": week_end.isoformat(),
            "start_date_jalali": format_jalali(week_start),
            "end_date_jalali": format_jalali(week_end),
            "forecast_sales": round(weekly_total, 2),
            "daily_sales": daily_sales,
        })

    return result


def build_year_weekly_forecast(jalali_year, plans):
    """
    Build weekly sales forecast for the full Jalali year.

    Weeks start on Saturday and end on Friday.
    Includes the complete weeks containing the first
    and last days of the Jalali year.
    """
    first_day_of_year = jalali_to_gregorian(
        jalali_year, 1, 1
    )

    last_day_of_year = jalali_to_gregorian(
        jalali_year,
        12,
        jalali_month_days(jalali_year, 12),
    )

    days_since_saturday = (
        first_day_of_year.weekday() - 5
    ) % 7

    first_week_start = (
        first_day_of_year
        - timedelta(days=days_since_saturday)
    )

    days_from_saturday = (
        last_day_of_year.weekday() - 5
    ) % 7

    last_week_start = (
        last_day_of_year
        - timedelta(days=days_from_saturday)
    )

    total_weeks = (
        (last_week_start - first_week_start).days // 7
    ) + 1

    result = []

    for week_number in range(1, total_weeks + 1):
        week_start = (
            first_week_start
            + timedelta(days=(week_number - 1) * 7)
        )

        week_end = week_start + timedelta(days=6)

        daily_sales = []
        weekly_total = 0.0

        for day_offset in range(7):
            current_day = week_start + timedelta(
                days=day_offset
            )

            amount = round(
                daily_forecast(current_day, plans), 2
            )

            daily_sales.append({
                "date": current_day.isoformat(),
                "jalali_date": format_jalali(current_day),
                "amount": amount,
            })

            weekly_total += amount

        result.append({
            "week_number": week_number,
            "start_date": week_start.isoformat(),
            "end_date": week_end.isoformat(),
            "start_date_jalali": format_jalali(week_start),
            "end_date_jalali": format_jalali(week_end),
            "forecast_sales": round(weekly_total, 2),
            "daily_sales": daily_sales,
        })

    return result


