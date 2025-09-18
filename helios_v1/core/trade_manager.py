import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
from datetime import date, timedelta

from helios_v1.core.data_sources import DataSource
from helios_v1 import config
from helios_v1.backtesting.data_models import Order, AccountState

def find_best_expiry_date(available_dates: List[date], today: date) -> date | None:
    """Finds the best expiry date within the desired DTE range."""
    for expiry in sorted(available_dates):
        dte = (expiry - today).days
        if config.MIN_DTE <= dte <= config.MAX_DTE:
            print(f"Found suitable expiry: {expiry} with DTE={dte}")
            return expiry
    print("No suitable expiry date found in the desired DTE range.")
    return None

def calculate_iron_condor_strikes(chain: pd.DataFrame, underlying_price: float, iv: float, dte: int) -> Dict | None:
    """Calculates the four strikes for an Iron Condor."""

    # Short Put Strike (closest to target delta)
    puts = chain[chain['option_type'] == 'put']
    short_put_strike_row = puts.iloc[(puts['delta'] - config.DELTA_TARGET).abs().argsort()[:1]]
    if short_put_strike_row.empty:
        return None
    short_put_strike = short_put_strike_row['strike_price'].iloc[0]

    # Short Call Strike (closest to target delta)
    calls = chain[chain['option_type'] == 'call']
    short_call_strike_row = calls.iloc[(calls['delta'] - (-config.DELTA_TARGET)).abs().argsort()[:1]]
    if short_call_strike_row.empty:
        return None
    short_call_strike = short_call_strike_row['strike_price'].iloc[0]

    # Wing width based on 1.3x expected move
    expected_move = underlying_price * (iv / 100) * np.sqrt(dte / 365)
    wing_width = round((expected_move * config.WING_STD_DEV_FACTOR) / 5) * 5 # Round to nearest 5

    long_put_strike = short_put_strike - wing_width
    long_call_strike = short_call_strike + wing_width

    print(f"Calculated Strikes: {long_put_strike}P / {short_put_strike}P / {short_call_strike}C / {long_call_strike}C")

    return {
        "long_put": long_put_strike,
        "short_put": short_put_strike,
        "short_call": short_call_strike,
        "long_call": long_call_strike,
        "wing_width": wing_width
    }

def calculate_position_size(account: AccountState, trade_details: Dict, llm_factor: float, macro_factor: float) -> int:
    """Calculates the number of contracts to trade."""
    max_loss_per_contract = trade_details['wing_width'] * 100 # Approx. max loss

    if max_loss_per_contract <= 0:
        return 0

    risk_per_trade = account.net_liquidity * config.MAX_LOSS_PERCENT_OF_NET_LIQ * llm_factor * macro_factor
    num_contracts = int(risk_per_trade // max_loss_per_contract)

    print(f"Position Size: Factors(LLM:{llm_factor}, Macro:{macro_factor}) -> {num_contracts} contracts.")
    return num_contracts

from helios_v1.backtesting.data_models import Position, OptionPosition

def generate_and_execute_trades(
    whitelist: List[Dict],
    data_source: DataSource,
    account: AccountState,
    today: date,
    macro_risk_factor: float
) -> List[Tuple[Position, List[Order]]]:
    """
    Generates trades and returns Position objects and their corresponding orders.
    """
    generated_trades = []
    for candidate in whitelist:
        ticker = candidate['ticker']
        print(f"\n--- Generating Trade for {ticker} ---")

        expiry_dates = data_source.get_expiry_dates(ticker)
        best_expiry = find_best_expiry_date(expiry_dates, today)
        if not best_expiry:
            continue

        dte = (best_expiry - today).days
        chain = data_source.get_option_chain(ticker, best_expiry)
        if chain.empty:
            continue

        underlying_price = 190.0 # Hardcoded for AAPL based on dummy data
        trade_details = calculate_iron_condor_strikes(chain, underlying_price, candidate['iv30'], dte)
        if not trade_details:
            continue

        llm_factor = candidate.get('llm_analysis', {}).get('position_sizing_factor', 1.0)
        num_contracts = calculate_position_size(account, trade_details, llm_factor, macro_risk_factor)
        if num_contracts == 0:
            print(f"Position size for {ticker} is 0. Skipping.")
            continue

        orders = [
            Order(symbol=f"{ticker}_{best_expiry.isoformat()}_P{trade_details['long_put']}", quantity=num_contracts, action='BUY_TO_OPEN', order_type='LIMIT'),
            Order(symbol=f"{ticker}_{best_expiry.isoformat()}_P{trade_details['short_put']}", quantity=num_contracts, action='SELL_TO_OPEN', order_type='LIMIT'),
            Order(symbol=f"{ticker}_{best_expiry.isoformat()}_C{trade_details['short_call']}", quantity=num_contracts, action='SELL_TO_OPEN', order_type='LIMIT'),
            Order(symbol=f"{ticker}_{best_expiry.isoformat()}_C{trade_details['long_call']}", quantity=num_contracts, action='BUY_TO_OPEN', order_type='LIMIT')
        ]

        # Create the Position object
        position_id = f"{ticker}_{best_expiry.isoformat()}_IC"
        position = Position(
            underlying_symbol=ticker,
            position_id=position_id,
            legs=[], # Legs will be added by the simulator during execution
            entry_timestamp=pd.to_datetime(today),
            expiry_date=best_expiry,
            short_put_strike=trade_details['short_put'],
            short_call_strike=trade_details['short_call'],
            initial_credit=0 # Will be calculated during execution
        )
        generated_trades.append((position, orders))
        print(f"Generated trade for {position_id} with {len(orders)} order legs.")

    return generated_trades
