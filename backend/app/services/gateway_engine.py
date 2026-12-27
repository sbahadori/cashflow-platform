
from datetime import date, timedelta
from typing import List


def calculate_gateway_cash_in(
    weekly_sales: List[dict],
    gateways: List[dict],
):
    """
    weekly_sales:
        [
            {
                "date": date,
                "amount": 1000000
            }
        ]

    gateways:
        [
            {
                "name": "Direct",
                "share_percent": 30,
                "settlement_days": 1,
                "fee_percent": 1
            }
        ]
    """

    result = {}

    total_share = sum(
        float(g["share_percent"])
        for g in gateways
    )

    if total_share > 100.0001:
        raise ValueError("Gateway shares cannot exceed 100%.")

    for gateway in gateways:
        name = gateway["name"]
        share = float(gateway["share_percent"]) / 100
        fee = float(gateway["fee_percent"]) / 100
        settlement_days = int(gateway["settlement_days"])

        result[name] = {}

        for sale in weekly_sales:
            sale_date = sale["date"]
            sale_amount = float(sale["amount"])

            gateway_amount = sale_amount * share
            net_amount = gateway_amount * (1 - fee)

            cash_date = sale_date + timedelta(
                days=settlement_days
            )

            cash_week = cash_date.isocalendar().week

            result[name][cash_week] = (
                result[name].get(cash_week, 0)
                + net_amount
            )

    return result


def summarize_gateway_cash_in(
    gateway_results: dict,
):
    summary = {}

    for gateway_name, weeks in gateway_results.items():
        summary[gateway_name] = {
            "total": round(sum(weeks.values()), 2),
            "weekly": {
                int(week): round(amount, 2)
                for week, amount in weeks.items()
            },
        }

    return summary
