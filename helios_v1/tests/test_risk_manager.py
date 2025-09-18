import unittest
from unittest.mock import MagicMock, patch
from datetime import date, timedelta

from helios_v1.core.risk_manager import filter_candidates_by_risk
from helios_v1.core.data_sources import DataSource
from helios_v1 import config

class TestRiskManager(unittest.TestCase):

    def setUp(self):
        """Set up a sample candidate for testing."""
        self.sample_candidate = [{"ticker": "TEST", "iv30": 50.0}]

    def test_candidate_rejected_by_hard_rule(self):
        """Tests that a candidate is rejected if there is an upcoming earnings report."""
        # --- Arrange ---
        mock_data_source = MagicMock(spec=DataSource)
        # Mock the calendar to return an earnings event
        mock_data_source.get_earnings_calendar.return_value = [{'report_date': date.today()}]

        # --- Act ---
        whitelist = filter_candidates_by_risk(self.sample_candidate, mock_data_source, date.today())

        # --- Assert ---
        self.assertEqual(len(whitelist), 0)
        mock_data_source.get_earnings_calendar.assert_called_once()

    @patch('helios_v1.core.risk_manager.call_llm_risk_analysis')
    def test_candidate_rejected_by_llm(self, mock_llm_call):
        """Tests that a candidate is rejected if the LLM flags it for risk."""
        # --- Arrange ---
        mock_data_source = MagicMock(spec=DataSource)
        # Mock the calendar to be clear
        mock_data_source.get_earnings_calendar.return_value = []

        # Mock the LLM to return a "risky" response
        mock_llm_call.return_value = {"binary_event": True, "rationale": "Test risk"}

        # --- Act ---
        whitelist = filter_candidates_by_risk(self.sample_candidate, mock_data_source, date.today())

        # --- Assert ---
        self.assertEqual(len(whitelist), 0)
        mock_llm_call.assert_called_once()

    @patch('helios_v1.core.risk_manager.call_llm_risk_analysis')
    def test_candidate_is_whitelisted(self, mock_llm_call):
        """Tests that a candidate passes all filters and is added to the whitelist."""
        # --- Arrange ---
        mock_data_source = MagicMock(spec=DataSource)
        mock_data_source.get_earnings_calendar.return_value = []

        mock_llm_call.return_value = {
            "binary_event": False,
            "confidence": 0.9,
            "rationale": "All clear"
        }
        config.LLM_CONFIDENCE_THRESHOLD = 0.85

        # --- Act ---
        whitelist = filter_candidates_by_risk(self.sample_candidate, mock_data_source, date.today())

        # --- Assert ---
        self.assertEqual(len(whitelist), 1)
        self.assertEqual(whitelist[0]['ticker'], "TEST")

if __name__ == '__main__':
    unittest.main()
