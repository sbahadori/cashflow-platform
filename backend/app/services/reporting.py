
import pandas as pd
from io import BytesIO


def marketing_report(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows)

    if df.empty:
        return pd.DataFrame(columns=[
            "medium",
            "week_number",
            "approved_budget",
            "actual_spend",
            "remaining_budget",
            "consumption_percent",
        ])

    df["remaining_budget"] = (
        df["approved_budget"] - df["actual_spend"]
    )

    df["consumption_percent"] = (
        df["actual_spend"]
        / df["approved_budget"].replace(0, pd.NA)
        * 100
    )

    return df


def export_excel(df: pd.DataFrame) -> bytes:
    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl",
    ) as writer:
        df.to_excel(
            writer,
            index=False,
            sheet_name="Report",
        )

    return output.getvalue()


def export_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(
        index=False,
        encoding="utf-8-sig",
    ).encode("utf-8-sig")
