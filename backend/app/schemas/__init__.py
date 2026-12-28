from datetime import date
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List


class MonthlyPlanInput(BaseModel):
    month: int = Field(ge=1, le=12)
    target: float = Field(ge=0)
    achievement_rate: float = Field(ge=0, le=200)
    weekly_shares: Optional[List[float]] = None


class MonthlyPlanOutput(MonthlyPlanInput):
    id: int
    forecast: float

    model_config = ConfigDict(from_attributes=True)


class AnnualPlanInput(BaseModel):
    year: int
    months: List[MonthlyPlanInput]


class GatewayInput(BaseModel):
    name: str
    share_percent: float = Field(ge=0, le=100)
    settlement_days: int = Field(ge=0, le=365)
    fee_percent: float = Field(ge=0, le=100)


class GatewayOutput(GatewayInput):
    id: int
    active: bool

    model_config = ConfigDict(from_attributes=True)


class GatewayWeeklyShareItem(BaseModel):
    gateway_id: int = Field(gt=0)
    weekly_shares: List[float] = Field(
        min_length=4,
        max_length=4,
    )


class GatewayMonthlySharesInput(BaseModel):
    year: int = Field(ge=1300, le=1600)
    month: int = Field(ge=1, le=12)
    gateways: List[GatewayWeeklyShareItem]

class GatewayAnnualWeeklyShareGatewayInput(BaseModel):
    gateway_id: int = Field(gt=0)
    share_percent: float = Field(ge=0, le=100)


class GatewayAnnualWeeklyShareWeekInput(BaseModel):
    week_start_date: date
    gateways: List[GatewayAnnualWeeklyShareGatewayInput]


class GatewayAnnualWeeklySharesInput(BaseModel):
    year: int = Field(ge=1300, le=1600)
    month: int = Field(ge=1, le=12)
    weeks: List[GatewayAnnualWeeklyShareWeekInput] = Field(
        min_length=1
    )
    

class ActualCashInInput(BaseModel):
    year: int
    month: int = Field(ge=1, le=12)
    week_number: int = Field(ge=1, le=13)
    actual_amount: float = Field(ge=0)


class AnnualActualCashInInput(BaseModel):
    year: int = Field(ge=1300, le=1600)
    week_start_date: date
    actual_amount: float = Field(ge=0)


class GatewayActualCashInItem(BaseModel):
    gateway_id: int = Field(gt=0)
    actual_amount: float = Field(ge=0)


class GatewayAnnualActualCashInInput(BaseModel):
    year: int = Field(ge=1300, le=1600)
    week_start_date: date
    gateways: List[GatewayActualCashInItem] = Field(
        min_length=1
    )


class MarketingMediumInput(BaseModel):
    name: str


class MarketingBudgetInput(BaseModel):
    year: int
    month: int = Field(ge=1, le=12)
    medium_id: int
    week_number: int = Field(ge=1, le=4)
    approved_budget: float = Field(ge=0)
    actual_spend: float = Field(ge=0)



class MarketingApprovedBudgetInput(BaseModel):
    year: int
    month: int = Field(ge=1, le=12)
    medium_id: int
    week_number: int = Field(ge=1, le=4)
    approved_budget: float = Field(ge=0)


class MarketingActualSpendInput(BaseModel):
    year: int
    month: int = Field(ge=1, le=12)
    medium_id: int
    week_number: int = Field(ge=1, le=4)
    actual_spend: float = Field(ge=0)
class ForecastWeekOutput(BaseModel):
    week_number: int
    start_date: str
    end_date: str
    forecast_sales: float
    expected_cash_in: float = 0


class MarketingSummaryOutput(BaseModel):
    total_budget: float
    total_actual: float
    remaining_budget: float
    consumption_percent: float

