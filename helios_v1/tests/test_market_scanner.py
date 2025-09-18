import unittest
from unittest.mock import MagicMock, patch
from datetime import date
import pandas as pd

from helios_v1.core.market_scanner import scan_for_candidates
from helios_v1.core.data_sources import DataSource
from helios_v1 import config

class TestMarketScanner(unittest.TestCase):

    @patch('helios_v1.core.market_scanner.calculate_iv_percentile')
    @patch('helios_v1.core.market_scanner.calculate_realized_volatility')
    def test_scan_for_candidates_with_passing_candidate(
        self, mock_calc_rv, mock_calc_ivp
    ):
        """
        Tests that a candidate is found when all its metrics meet the criteria.
        """
        # --- Arrange ---
        # Mock the calculation functions to return ideal values
        mock_calc_ivp.return_value = 0.90  # Above threshold of 0.80
        mock_calc_rv.return_value = 20.0

        # Create a mock data source
        mock_data_source = MagicMock(spec=DataSource)
        # Configure the mock to return data that creates a large IV spread
        mock_data_source.get_current_iv.return_value = 50.0 # High IV
        # FIX: Return an empty DataFrame to avoid a TypeError, since the downstream
        # function `calculate_realized_volatility` is mocked anyway.
        mock_data_source.get_daily_prices.return_value = pd.DataFrame({'close': []})
        mock_data_source.get_historical_iv.return_value = None

        # Override the stock list for a focused test
        config.CANDIDATE_STOCKS = ["TEST"]

        # --- Act ---
        candidates = scan_for_candidates(mock_data_source, today=date(2025, 1, 1))

        # --- Assert ---
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]['ticker'], "TEST")
        self.assertEqual(candidates[0]['iv30'], 50.0)
        self.assertEqual(candidates[0]['ivp'], 0.90)
        # Check if the spread is calculated correctly (50.0 - 20.0 = 30.0)
        self.assertEqual(candidates[0]['iv_spread'], 30.0)

    @patch('helios_v1.core.market_scanner.calculate_iv_percentile')
    @patch('helios_v1.core.market_scanner.calculate_realized_volatility')
    def test_scan_for_candidates_with_failing_ivp(
        self, mock_calc_rv, mock_calc_ivp
    ):
        """
        Tests that a candidate is rejected if its IVP is too low.
        """
        # --- Arrange ---
        # Mock the IVP to be below the threshold
        mock_calc_ivp.return_value = 0.50  # Below threshold of 0.80
        mock_calc_rv.return_value = 20.0

        mock_data_source = MagicMock(spec=DataSource)
        mock_data_source.get_current_iv.return_value = 50.0

        config.CANDIDATE_STOCKS = ["TEST"]

        # --- Act ---
        candidates = scan_for_candidates(mock_data_source, today=date(2025, 1, 1))

        # --- Assert ---
        self.assertEqual(len(candidates), 0)

if __name__ == '__main__':
    unittest.main()
