
from datetime import date

from app.services.forecast_engine import (
    DEFAULT_WEEKLY_SHARES,
    month_forecast,
    validate_shares,
    daily_forecast,
    build_13_week_forecast,
    jalali_to_gregorian,
)


def test_default_shares():
    assert sum(DEFAULT_WEEKLY_SHARES) == 100


def test_validate_shares():
    assert validate_shares([30, 25, 20, 25]) == [
        30, 25, 20, 25
    ]


def test_invalid_shares():
    try:
        validate_shares([30, 25, 20, 20])
        assert False
    except ValueError:
        assert True


def test_month_forecast():
    assert month_forecast(100000, 80) == 80000


def test_daily_forecast():
    plans = {
        (1405, 1): {
            "target": 310000,
            "achievement_rate": 100,
            "weekly_shares": [30, 25, 20, 25],
        }
    }

    first_day = jalali_to_gregorian(1405, 1, 1)

    amount = daily_forecast(first_day, plans)

    # فروردین 31 روز دارد.
    # سهم هفته اول 30 درصد و تعداد روزهای آن 7 روز است.
    assert round(amount, 2) == round(310000 * 0.30 / 7, 2)


def test_thirteen_weeks():
    plans = {
        (1405, month): {
            "target": 100000,
            "achievement_rate": 100,
            "weekly_shares": [30, 25, 20, 25],
        }
        for month in range(1, 13)
    }

    result = build_13_week_forecast(
        1405,
        1,
        plans,
    )

    assert len(result) == 13
    assert result[0]["week_number"] == 1
    assert result[-1]["week_number"] == 13
    assert len(result[0]["daily_sales"]) == 7
