import pandas as pd
from datetime import date, datetime
from pathlib import Path

# Import all necessary components
from helios_v1.backtesting.simulator import Simulator
from helios_v1.core.data_sources import BacktestDataSource
from helios_v1.core.market_scanner import scan_for_candidates
from helios_v1.core.risk_manager import filter_candidates_by_risk
from helios_v1.core.trade_manager import generate_and_execute_trades
from helios_v1.core.macro_risk_manager import get_macro_risk_factor
from helios_v1.core.reporter import generate_daily_report
from helios_v1.backtesting.data_models import AccountState, Position, Order

def full_strategy_pipeline(scan_date: date, account: AccountState, data_source: BacktestDataSource):
    """
    This function represents the logic that runs each day to find new trades.
    It chains together the scanner, risk manager, and trade manager.
    """
    # Step 0: Macro Risk Assessment
    macro_risk_factor = get_macro_risk_factor(data_source)
    if macro_risk_factor == 0:
        print("Macro risk factor is 0. No new trades will be opened today.")
        return []

    # Step 1: Market Scanning
    candidates = scan_for_candidates(data_source=data_source, today=scan_date)
    if not candidates:
        return []

    # Step 2: Risk Management
    whitelist = filter_candidates_by_risk(candidates, data_source, scan_date)
    if not whitelist:
        return []

    # Step 3: Trade Generation
    generated_trades = generate_and_execute_trades(whitelist, data_source, account, scan_date, macro_risk_factor)
    return generated_trades

def run_backtest():
    """
    Main function to set up and run a backtest simulation.
    This example demonstrates a multi-day run where a trade is opened and later closed.
    """
    print("--- Running Full Backtest Simulation ---")

    # --- Load All Data ---
    # Note: This requires dummy data files to be present in the /data directory.
    # A utility script could be created to generate this data.
    script_dir = Path(__file__).resolve().parent
    data_dir = script_dir / 'data'

    try:
        # This data is used to find candidates
        market_data_path = data_dir / 'dummy_market_data.csv'
        market_df = pd.read_csv(market_data_path, parse_dates=['timestamp'])
        market_df.set_index(['timestamp', 'symbol'], inplace=True)
        market_df.sort_index(inplace=True)

        # This data is used to get prices for P/L calculation
        option_prices_path = data_dir / 'dummy_option_prices.csv'
        option_prices_df = pd.read_csv(option_prices_path, parse_dates=['timestamp'])

        print("All dummy data loaded successfully.")
    except FileNotFoundError as e:
        print(f"Error: Could not load data file. {e}")
        print("Please ensure dummy data files exist in the 'helios_v1/data' directory.")
        return

    # --- Simulation Setup ---
    start_date = datetime(2025, 1, 25)
    end_date = datetime(2025, 2, 5)
    initial_capital = 100_000.0

    sim = Simulator(
        start_date=start_date,
        end_date=end_date,
        initial_capital=initial_capital,
        market_data=market_df,
        option_prices=option_prices_df
    )

    # --- Define the daily pipeline function to pass to the simulator ---
    def daily_pipeline(current_date: date, account: AccountState):
        data_source = BacktestDataSource(historical_data=sim.market_data, current_timestamp=current_date)
        return full_strategy_pipeline(current_date, account, data_source)

    # --- Run Simulation ---
    sim.run(strategy_pipeline=daily_pipeline)

    # --- Generate Final Report ---
    report = generate_daily_report(sim, end_date.date())
    print("\n\n--- FINAL SIMULATION REPORT ---")
    print(report)
    print("-----------------------------")


if __name__ == "__main__":
    # The main entry point runs a comprehensive backtest simulation.
    run_backtest()
