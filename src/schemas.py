from pydantic import BaseModel, Field, conint
from datetime import datetime
from typing import Optional, Dict

class TickerIn(BaseModel):
    symbol: str = Field(..., min_length=1)

class TickerOut(BaseModel):
    symbol: str
    name: Optional[str] = None
    interval_seconds: Optional[int] = 60

class PricePoint(BaseModel):
    ticker: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float

class BuySellRequest(BaseModel):
    symbol: str
    qty: conint(gt=0)
    # market order only for now

class OrderOut(BaseModel):
    id: str
    user: str
    symbol: str
    qty: int
    side: str
    price: float
    timestamp: datetime

class PortfolioOut(BaseModel):
    username: str
    cash_balance: float
    holdings: Dict[str, int]