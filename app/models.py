"""Data models for stock trading transactions."""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class TradeAction(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class Transaction(BaseModel):
    """Single stock transaction record."""
    date: datetime
    symbol: str
    name: str
    exchange: Optional[str] = ""
    quantity: int
    price: float
    action: TradeAction
    fee: float = 0.0
    currency: str = "CNY"
    total: Optional[float] = None

    def __init__(self, **data):
        super().__init__(**data)
        if self.total is None:
            self.total = self.quantity * self.price

    class Config:
        json_encoders = {
            datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S")
        }


class CalculationRequest(BaseModel):
    """Request parameters for profit calculation."""
    method: str = Field(default="fifo", description="Calculation method: 'fifo' or 'weighted_avg'")
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class StockProfit(BaseModel):
    """Profit summary for a single stock."""
    symbol: str
    name: str
    currency: str
    total_buy_quantity: int = 0
    total_sell_quantity: int = 0
    total_buy_amount: float = 0.0
    total_sell_amount: float = 0.0
    total_fee: float = 0.0
    realized_profit: float = 0.0
    remaining_quantity: int = 0
    remaining_cost: float = 0.0


class CalculationResult(BaseModel):
    """Complete calculation result."""
    method: str
    start_date: Optional[str]
    end_date: Optional[str]
    stocks: list[StockProfit]
    total_realized_profit: float
    total_fee: float
    transaction_count: int
