
from datetime import date, timedelta

from app.services.forecast_engine import (
    gregorian_to_jalali,
    jalali_to_gregorian,
    daily_forecast,
)


def get_gateway_week_number(sale_date: date) -> tuple[int, int, int]:
    """
    Determine Jalali year, month and calendar week number
    for a sale date.

    Weeks start on Saturday.
    Week numbers above 4 use week 4 shares.
    """
    jalali = gregorian_to_jalali(sale_date)

    first_day = jalali_to_gregorian(
        jalali.year,
        jalali.month,
        1,
    )

    days_since_saturday = (first_day.weekday() - 5) % 7
    first_week_start = first_day - timedelta(
        days=days_since_saturday
    )

    week_index = (
        sale_date - first_week_start
    ).days // 7

    week_number = min(week_index + 1, 4)

    return jalali.year, jalali.month, week_number


def calculate_cashflow(
    weekly_forecast: list[dict],
    gateways: list[dict],
    gateway_monthly_shares: dict,
):
    if not weekly_forecast:
        return []

    first_day = date.fromisoformat(
        weekly_forecast[0]["start_date"]
    )

    result = []

    for week in weekly_forecast:
        result.append({
            "week_number": week["week_number"],
            "start_date": week["start_date"],
            "end_date": week["end_date"],
            "start_date_jalali": week.get("start_date_jalali"),
            "end_date_jalali": week.get("end_date_jalali"),
            "forecast_sales": float(week["forecast_sales"]),
            "expected_cash_in": 0.0,
        })

    for gateway in gateways:
        gateway_id = gateway["gateway_id"]

        default_share = (
            float(gateway["share_percent"]) / 100
        )

        fee = float(gateway["fee_percent"]) / 100
        settlement_days = int(gateway["settlement_days"])

        for week in weekly_forecast:
            for daily_sale in week["daily_sales"]:
                sale_date = date.fromisoformat(
                    daily_sale["date"]
                )

                sale_amount = float(daily_sale["amount"])

                jalali_year, jalali_month, gateway_week = (
                    get_gateway_week_number(sale_date)
                )

                custom_share = gateway_monthly_shares.get(
                    (
                        jalali_year,
                        jalali_month,
                        gateway_week,
                        gateway_id,
                    )
                )

                share = (
                    float(custom_share) / 100
                    if custom_share is not None
                    else default_share
                )

                cash_date = sale_date + timedelta(
                    days=settlement_days
                )

                cash_week_index = (
                    cash_date - first_day
                ).days // 7

                if 0 <= cash_week_index < len(result):
                    net_cash = (
                        sale_amount
                        * share
                        * (1 - fee)
                    )

                    result[cash_week_index][
                        "expected_cash_in"
                    ] += net_cash

    for row in result:
        row["expected_cash_in"] = round(
            row["expected_cash_in"], 2
        )

    return result



def calculate_annual_cashflow(
    weekly_forecast: list[dict],
    gateways: list[dict],
    gateway_annual_weekly_shares: dict,
    plans: dict,
):
    """
    Calculate annual expected cash inflows by gateway.

    Includes:
    - Settlements from sales before the first forecast week.
    - Settlements during all forecast weeks.
    - Carryover settlements after the last forecast week.

    Weeks start on Saturday.
    """

    if not weekly_forecast:
        return {
            "weeks": [],
            "carryover": {
                "expected_cash_in": 0.0,
                "gateway_cash_ins": [],
            },
        }

    first_day = date.fromisoformat(
        weekly_forecast[0]["start_date"]
    )

    last_day = date.fromisoformat(
        weekly_forecast[-1]["end_date"]
    )

    result = []

    for week in weekly_forecast:
        result.append({
            "week_number": week["week_number"],
            "start_date": week["start_date"],
            "end_date": week["end_date"],
            "start_date_jalali": week.get("start_date_jalali"),
            "end_date_jalali": week.get("end_date_jalali"),
            "forecast_sales": float(week["forecast_sales"]),
            "expected_cash_in": 0.0,
            "gateway_cash_ins": [],
        })

    # Initialize gateway amounts for every week.
    weekly_gateway_totals = []

    for _ in result:
        weekly_gateway_totals.append({
            gateway["gateway_id"]: 0.0
            for gateway in gateways
        })

    carryover_gateway_totals = {
        gateway["gateway_id"]: 0.0
        for gateway in gateways
    }

    max_settlement_days = max(
        (
            int(gateway["settlement_days"])
            for gateway in gateways
        ),
        default=0,
    )

    # Include sales before the first forecast week.
    previous_sales = []

    for day_offset in range(max_settlement_days, 0, -1):
        sale_date = first_day - timedelta(days=day_offset)

        sale_amount = daily_forecast(
            sale_date,
            plans,
        )

        previous_sales.append({
            "date": sale_date.isoformat(),
            "amount": sale_amount,
        })

    # Collect previous sales and all forecast sales.
    all_daily_sales = previous_sales.copy()

    for week in weekly_forecast:
        all_daily_sales.extend(
            week["daily_sales"]
        )

    for gateway in gateways:
        gateway_id = gateway["gateway_id"]

        default_share = (
            float(gateway["share_percent"]) / 100
        )

        fee = float(gateway["fee_percent"]) / 100

        settlement_days = int(
            gateway["settlement_days"]
        )

        for daily_sale in all_daily_sales:
            sale_date = date.fromisoformat(
                daily_sale["date"]
            )

            sale_amount = float(
                daily_sale["amount"]
            )

            if sale_amount == 0:
                continue

            # Determine Saturday of the sale's week.
            week_start_date = sale_date - timedelta(
                days=(sale_date.weekday() - 5) % 7
            )

            custom_share = gateway_annual_weekly_shares.get(
                (week_start_date, gateway_id)
            )

            share = (
                float(custom_share) / 100
                if custom_share is not None
                else default_share
            )

            cash_date = sale_date + timedelta(
                days=settlement_days
            )

            net_cash = (
                sale_amount
                * share
                * (1 - fee)
            )

            if cash_date < first_day:
                continue

            if cash_date > last_day:
                carryover_gateway_totals[gateway_id] += net_cash
                continue

            cash_week_index = (
                cash_date - first_day
            ).days // 7

            if 0 <= cash_week_index < len(result):
                weekly_gateway_totals[cash_week_index][
                    gateway_id
                ] += net_cash

    # Build gateway-level weekly output.
    for index, row in enumerate(result):
        gateway_details = []

        for gateway in gateways:
            gateway_id = gateway["gateway_id"]

            gateway_amount = round(
                weekly_gateway_totals[index][gateway_id],
                2,
            )

            gateway_details.append({
                "gateway_id": gateway_id,
                "name": gateway["name"],
                "expected_cash_in": gateway_amount,
            })

        row["gateway_cash_ins"] = gateway_details

        # Total is calculated from the displayed gateway amounts.
        row["expected_cash_in"] = round(
            sum(
                item["expected_cash_in"]
                for item in gateway_details
            ),
            2,
        )

    # Build carryover gateway breakdown.
    carryover_details = []

    for gateway in gateways:
        gateway_id = gateway["gateway_id"]

        carryover_details.append({
            "gateway_id": gateway_id,
            "name": gateway["name"],
            "expected_cash_in": round(
                carryover_gateway_totals[gateway_id],
                2,
            ),
        })

    carryover_total = round(
        sum(
            item["expected_cash_in"]
            for item in carryover_details
        ),
        2,
    )

    return {
        "weeks": result,
        "carryover": {
            "expected_cash_in": carryover_total,
            "gateway_cash_ins": carryover_details,
        },
    }
