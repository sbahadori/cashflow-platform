
from datetime import date, timedelta


def calculate_cashflow(
    weekly_forecast: list[dict],
    gateways: list[dict],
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
            "forecast_sales": float(week["forecast_sales"]),
            "expected_cash_in": 0.0,
        })

    for gateway in gateways:
        share = float(gateway["share_percent"]) / 100
        fee = float(gateway["fee_percent"]) / 100
        settlement_days = int(gateway["settlement_days"])

        for week in weekly_forecast:
            for daily_sale in week["daily_sales"]:
                sale_date = date.fromisoformat(
                    daily_sale["date"]
                )

                sale_amount = float(daily_sale["amount"])

                cash_date = sale_date + timedelta(
                    days=settlement_days
                )

                cash_week_index = (
                    cash_date - first_day
                ).days // 7

                if 0 <= cash_week_index < len(result):
                    net_cash = (
                        sale_amount * share * (1 - fee)
                    )

                    result[cash_week_index][
                        "expected_cash_in"
                    ] += net_cash

    for row in result:
        row["expected_cash_in"] = round(
            row["expected_cash_in"], 2
        )

    return result
