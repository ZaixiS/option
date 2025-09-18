from pydantic import BaseModel
from typing import List, Dict
from datetime import datetime

class AccountState(BaseModel):
    """Represents the state of our simulated brokerage account."""
    cash: float
    net_liquidity: float
    positions: Dict[str, 'Position'] = {}
    timestamp: datetime

class OptionPosition(BaseModel):
    """Represents a single leg of an option position."""
    contract_symbol: str
    quantity: int
    avg_price: float
    current_price: float
    pnl: float = 0.0

class Greeks(BaseModel):
    """Represents the greeks of a position or portfolio."""
    delta: float = 0.0
    gamma: float = 0.0
    vega: float = 0.0
    theta: float = 0.0

class Position(BaseModel):
    """Represents a full position (e.g., an Iron Condor)."""
    underlying_symbol: str
    position_id: str # e.g., 'AAPL_20250301_IC'
    legs: List[OptionPosition]
    entry_timestamp: datetime
    expiry_date: date
    short_put_strike: float
    short_call_strike: float
    initial_credit: float
    current_pnl: float = 0.0
    greeks: Greeks = Greeks()

class Order(BaseModel):
    """Represents a trade order to be executed by the simulator."""
    symbol: str
    quantity: int
    order_type: str # e.g., 'LIMIT', 'MARKET'
    action: str # e.g., 'BUY_TO_OPEN', 'SELL_TO_CLOSE'
    limit_price: float | None = None
