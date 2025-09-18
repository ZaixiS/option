import unittest
import pandas as pd
from unittest.mock import MagicMock
from datetime import date, timedelta

from helios_v1.core.trade_manager import generate_and_execute_trades, find_best_expiry_date, calculate_iron_condor_strikes, calculate_position_size
from helios_v1.core.data_sources import DataSource
from helios_v1.backtesting.data_models import AccountState

class TestTradeManager(unittest.TestCase):

    def setUp(self):
        """Set up common test data."""
        self.today = date(2025, 1, 1)
        self.account = AccountState(cash=100_000, net_liquidity=100_000, timestamp=self.today)
        self.sample_whitelist = [{
            "ticker": "TEST",
            "iv30": 45.0,
            "llm_analysis": {"position_sizing_factor": 1.0}
        }]

    def test_find_best_expiry_date(self):
        """Tests the expiry date selection logic."""
        available_dates = [
            self.today + timedelta(days=10), # Too short
            self.today + timedelta(days=30), # Just right
            self.today + timedelta(days=50), # Too long
        ]
        best_date = find_best_expiry_date(available_dates, self.today)
        self.assertEqual(best_date, self.today + timedelta(days=30))

    def test_calculate_iron_condor_strikes(self):
        """Tests the strike calculation logic."""
        chain_data = {
            'strike_price': [90, 95, 105, 110],
            'option_type': ['put', 'put', 'call', 'call'],
            'delta': [0.14, 0.20, -0.16, -0.22]
        }
        chain_df = pd.DataFrame(chain_data)
        # underlying_price, iv, dte
        details = calculate_iron_condor_strikes(chain_df, 100, 45.0, 35)

        self.assertIsNotNone(details)
        self.assertEqual(details['short_put'], 90)
        self.assertEqual(details['short_call'], 105)
        # Expected move = 100 * 0.45 * sqrt(35/365) = 13.9
        # Wing width = round(13.9 * 1.3 / 5) * 5 = round(3.6) * 5 = 20
        self.assertEqual(details['wing_width'], 20)
        self.assertEqual(details['long_put'], 70)
        self.assertEqual(details['long_call'], 125)

    def test_calculate_position_size(self):
        """Tests the position sizing logic with risk factors."""
        trade_details = {'wing_width': 20}

        # Test with no risk factors
        self.account.net_liquidity = 450_000
        size = calculate_position_size(self.account, trade_details, llm_factor=1.0, macro_factor=1.0)
        # risk_capital = 450000 * 0.007 = 3150. max_loss = 20 * 100 = 2000.
        # num_contracts = int(3150 / 2000) = 1
        self.assertEqual(size, 1)

        # Test with LLM factor reducing size
        size_llm_risk = calculate_position_size(self.account, trade_details, llm_factor=0.5, macro_factor=1.0)
        # risk_capital = 3150 * 0.5 = 1575
        # num_contracts = int(1575 / 2000) = 0
        self.assertEqual(size_llm_risk, 0)

        # Test with macro risk factor reducing size
        self.account.net_liquidity = 600_000
        size_no_macro = calculate_position_size(self.account, trade_details, llm_factor=1.0, macro_factor=1.0)
        # risk_capital = 600000 * 0.007 = 4200
        # num_contracts = int(4200 / 2000) = 2
        self.assertEqual(size_no_macro, 2)

        size_macro_risk = calculate_position_size(self.account, trade_details, llm_factor=1.0, macro_factor=0.5)
        # risk_capital = 4200 * 0.5 = 2100
        # num_contracts = int(2100 / 2000) = 1
        self.assertEqual(size_macro_risk, 1)


if __name__ == '__main__':
    unittest.main()
