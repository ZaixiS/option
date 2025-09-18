import pandas as pd
import numpy as np
import json
from typing import List, Dict
from datetime import date, timedelta

from helios_v1.core.data_sources import DataSource
from helios_v1 import config

def calculate_realized_volatility(prices: pd.Series, window: int = 20) -> float:
    """Calculates the annualized realized volatility."""
    if prices.size < window:
        return np.nan
    log_returns = np.log(prices / prices.shift(1))
    daily_std = log_returns.std()
    annualized_vol = daily_std * np.sqrt(252)  # 252 trading days in a year
    return annualized_vol * 100 # Return as a percentage

def calculate_iv_percentile(current_iv: float, historical_iv: pd.Series) -> float:
    """Calculates the Implied Volatility Percentile over the last year."""
    if historical_iv.empty:
        return np.nan
    rank = historical_iv[historical_iv < current_iv].count()
    percentile = rank / historical_iv.count()
    return percentile

def scan_for_candidates(data_source: DataSource, today: date) -> List[Dict]:
    """
    Scans through a list of stocks and identifies potential trading candidates
    based on volatility metrics.

    Args:
        data_source: An object that conforms to the DataSource interface.
        today: The date for which to perform the scan.

    Returns:
        A list of dictionaries, where each dictionary represents a candidate.
    """
    candidates = []

    # Define date ranges for historical data
    one_year_ago = today - timedelta(days=365)

    for ticker in config.CANDIDATE_STOCKS:
        print(f"\n--- Scanning {ticker} ---")
        try:
            # 1. Get current IV
            current_iv = data_source.get_current_iv(ticker)

            # 2. Get historical prices to calculate RV
            prices_df = data_source.get_daily_prices(ticker, one_year_ago, today)
            rv20 = calculate_realized_volatility(prices_df['close'], window=20)

            # 3. Get historical IV to calculate IVP
            hist_iv_series = data_source.get_historical_iv(ticker, one_year_ago, today)
            ivp = calculate_iv_percentile(current_iv, hist_iv_series)

            # For now, IVZ and Bid-Ask spread are skipped as per plan

            print(f"Metrics for {ticker}: IV={current_iv:.2f}%, RV20={rv20:.2f}%, IVP={ivp:.2f}")

            # 4. Apply filtering logic from config
            iv_spread = current_iv - rv20

            if (ivp >= config.IVP_THRESHOLD and
                iv_spread >= config.IV_SPREAD_THRESHOLD):

                candidate_data = {
                    "ticker": ticker,
                    "scan_date": today.isoformat(),
                    "iv30": current_iv,
                    "rv20": rv20,
                    "ivp": ivp,
                    "iv_spread": iv_spread
                }
                candidates.append(candidate_data)
                print(f"✅ {ticker} is a potential candidate.")
            else:
                print(f"❌ {ticker} did not meet criteria.")

        except Exception as e:
            print(f"Could not process {ticker}. Reason: {repr(e)}")
            continue

    return candidates

def save_candidates_to_file(candidates: List[Dict], filepath: str = "data/candidates.jsonl"):
    """Saves the list of candidates to a JSONL file."""
    # This function assumes the 'data' directory exists.
    # We will need to handle its creation robustly.
    with open(filepath, 'w') as f:
        for candidate in candidates:
            f.write(json.dumps(candidate) + '\n')
    print(f"\nSaved {len(candidates)} candidates to {filepath}")
