import pandas as pd
from datetime import datetime, timedelta
from typing import Callable, List

from helios_v1.backtesting.data_models import AccountState, Order, Position, OptionPosition, Greeks
from helios_v1.core.position_manager import manage_open_positions

class Simulator:
    """Core engine for backtesting. Simulates time, market data, and order execution."""

    def __init__(self, start_date: datetime, end_date: datetime, initial_capital: float, market_data: pd.DataFrame, option_prices: pd.DataFrame):
        self.start_date = start_date
        self.end_date = end_date
        self.initial_capital = initial_capital
        self.market_data = market_data
        self.option_prices = option_prices # New data for option prices
        self.account = AccountState(
            cash=initial_capital,
            net_liquidity=initial_capital,
            timestamp=start_date,
            positions={}
        )
        self.trade_log: List[Order] = []
        self.equity_curve = pd.Series(dtype=float)

    def _get_market_data_for_timestamp(self, timestamp: datetime):
        # This can be expanded to return both market and option data
        return self.market_data.loc[timestamp] if timestamp in self.market_data.index else None

    def _update_portfolio_pnl(self, timestamp: datetime):
        """Updates the P/L of all open positions based on current market prices."""
        if not self.account.positions:
            return

        total_pnl = 0
        for pos_id, position in self.account.positions.items():
            position_pnl = 0
            for leg in position.legs:
                try:
                    current_price = self.option_prices.loc[(self.option_prices['timestamp'] == timestamp.strftime('%Y-%m-%d')) &
                                                           (self.option_prices['contract_symbol'] == leg.contract_symbol), 'mid_price'].iloc[0]
                    # This is the corrected P/L formula
                    leg.pnl = (current_price - leg.avg_price) * leg.quantity * 100 # quantity is negative for short
                    position_pnl += leg.pnl
                except IndexError:
                    # No price for this leg on this day, P/L unchanged
                    position_pnl += leg.pnl

            position.current_pnl = position_pnl
            total_pnl += position_pnl

        self.account.net_liquidity = self.initial_capital + total_pnl

    def _execute_order(self, order: Order, position_id: str, timestamp: datetime):
        """Simulates order execution, updating cash and position legs."""
        if position_id not in self.account.positions:
            print(f"Error: Cannot execute order for non-existent position {position_id}")
            return

        position = self.account.positions[position_id]

        if order.action in ['BUY_TO_OPEN', 'SELL_TO_OPEN']:
            try:
                price = self.option_prices.loc[(self.option_prices['timestamp'] == timestamp.strftime('%Y-%m-%d')) &
                                               (self.option_prices['contract_symbol'] == order.symbol), 'mid_price'].iloc[0]
            except IndexError:
                print(f"Warning: Could not find price for {order.symbol} on {timestamp.date()}. Order failed.")
                return

            quantity = -order.quantity if 'SELL' in order.action else order.quantity
            cash_change = price * quantity * 100

            position.initial_credit -= cash_change
            self.account.cash += cash_change

            position.legs.append(OptionPosition(
                contract_symbol=order.symbol,
                quantity=quantity,
                avg_price=price,
                current_price=price
            ))
            print(f"Executed OPEN for leg {order.symbol} @ ${price:.2f}")

        elif order.action in ['BUY_TO_CLOSE', 'SELL_TO_CLOSE']:
            # Simplified closing logic: we assume the whole position is removed at once.
            # A real implementation would debit cash based on closing prices.
            print(f"Executed CLOSE for position {position_id}")
            # The P/L is already baked into the net_liquidity calculation.
            # We just need to update the cash to reflect the closing of the position.
            self.account.cash += position.current_pnl
            del self.account.positions[position_id]

        self.trade_log.append(order)

    def run(self, strategy_pipeline: Callable):
        """Runs the main simulation loop."""
        current_date = self.start_date
        while current_date <= self.end_date:
            self.account.timestamp = current_date

            self._update_portfolio_pnl(current_date)

            data_source = BacktestDataSource(historical_data=self.market_data, current_timestamp=current_date)
            exit_orders = manage_open_positions(self.account, data_source, current_date.date())
            if exit_orders:
                print(f"\n--- Position Manager Action on {current_date.date()} ---")
                # This assumes all closing orders are for one position.
                pos_id_to_close = exit_orders[0].symbol.split('_')[0] + "_" + exit_orders[0].symbol.split('_')[1] + "_IC"
                for order in exit_orders:
                    self._execute_order(order, pos_id_to_close, current_date)

            if not self.account.positions:
                print(f"\n--- Running Strategy Pipeline on {current_date.date()} ---")
                generated_trades = strategy_pipeline(current_date.date(), self.account, data_source)
                for position, orders in generated_trades:
                    self.account.positions[position.position_id] = position
                    for order in orders:
                        self._execute_order(order, position.position_id, current_date)

            self.equity_curve[current_date] = self.account.net_liquidity
            print(f"End of Day {current_date.date()}: Net Liquidity: ${self.account.net_liquidity:,.2f}, Open Positions: {len(self.account.positions)}")

            current_date += timedelta(days=1)

        print("\nSimulation complete.")
        self._generate_report()

    def _generate_report(self):
        """Generates a summary report of the backtest performance."""
        print("\n--- Backtest Performance Report ---")
        print(f"Initial Capital: ${self.initial_capital:,.2f}")
        print(f"Ending Net Liquidity: ${self.account.net_liquidity:,.2f}")
        total_return = (self.account.net_liquidity / self.initial_capital) - 1
        print(f"Total Return: {total_return:.2%}")
        print(f"Total Trades Logged: {len(self.trade_log)}")
        print("---------------------------------")
