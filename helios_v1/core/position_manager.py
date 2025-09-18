from typing import List, Dict
from datetime import date

from helios_v1.backtesting.data_models import AccountState, Order, Position
from helios_v1.core.data_sources import DataSource
from helios_v1 import config

def check_for_take_profit(position: Position) -> bool:
    """Checks if a position has reached its take-profit target."""
    if position.initial_credit <= 0: return False

    profit_target = position.initial_credit * config.TAKE_PROFIT_TARGET_PERCENT
    return position.current_pnl >= profit_target

def check_for_stop_loss(position: Position, underlying_price: float) -> bool:
    """Checks if a position has hit its stop-loss triggers."""
    # P/L based stop loss
    loss_target = -position.initial_credit * config.STOP_LOSS_TARGET_PERCENT
    if position.current_pnl <= loss_target:
        print(f"Stop-loss triggered for {position.position_id} due to P/L.")
        return True

    # Strike touch based stop loss
    if underlying_price > 0: # Ensure we have a valid price
        if underlying_price >= position.short_call_strike or underlying_price <= position.short_put_strike:
            print(f"Stop-loss triggered for {position.position_id} due to strike touch.")
            return True

    return False

def check_for_roll(position: Position, today: date) -> bool:
    """Checks if a position needs to be rolled forward."""
    dte = (position.expiry_date - today).days
    if dte <= config.ROLL_DTE_TRIGGER:
        print(f"Roll triggered for {position.position_id} with DTE={dte}.")
        return True
    return False

def generate_closing_order(position: Position) -> List[Order]:
    """Generates the orders needed to close a position."""
    closing_orders = []
    for leg in position.legs:
        closing_action = 'BUY_TO_CLOSE' if leg.quantity < 0 else 'SELL_TO_CLOSE'
        order = Order(
            symbol=leg.contract_symbol,
            quantity=abs(leg.quantity),
            order_type='MARKET', # Use market order to ensure closure
            action=closing_action
        )
        closing_orders.append(order)
    print(f"Generated closing orders for {position.position_id}")
    return closing_orders

def manage_open_positions(account: AccountState, data_source: DataSource, today: date) -> List[Order]:
    """
    The main function to manage all open positions.
    It checks rules and returns orders for any actions that need to be taken.
    """
    all_orders_to_execute = []
    for position_id, position in account.positions.items():

        # P/L and Greeks for the position must be updated before this function is called.

        if check_for_take_profit(position):
            print(f"ACTION: Take Profit triggered for {position_id}.")
            all_orders_to_execute.extend(generate_closing_order(position))
            continue # Move to next position once an action is taken

        underlying_price = data_source.get_current_underlying_price(position.underlying_symbol)
        if check_for_stop_loss(position, underlying_price):
            print(f"ACTION: Stop Loss triggered for {position_id}.")
            all_orders_to_execute.extend(generate_closing_order(position))
            continue

        if check_for_roll(position, today):
            print(f"ACTION: Roll triggered for {position_id}.")
            # Roll logic is complex: close current position and open a new one.
            # all_orders_to_execute.extend(generate_closing_order(position))
            # all_orders_to_execute.extend(generate_new_trade_for_roll(...))
            continue

    return all_orders_to_execute
