from abc import ABC, abstractmethod
import pandas as pd
from datetime import date, timedelta
from typing import List, Dict
from polygon import RESTClient

from helios_v1.config import POLYGON_API_KEY

class DataSource(ABC):
    """Abstract base class for data sources, ensuring a consistent interface."""

    @abstractmethod
    def get_daily_prices(self, ticker: str, start_date: date, end_date: date) -> pd.DataFrame:
        """Fetches historical daily prices (OHLCV)."""
        pass

    @abstractmethod
    def get_current_iv(self, ticker: str) -> float:
        """Fetches the current (or point-in-time) 30-day implied volatility."""
        pass

    @abstractmethod
    def get_historical_iv(self, ticker: str, start_date: date, end_date: date) -> pd.Series:
        """Fetches a time series of historical 30-day implied volatility."""
        pass

    @abstractmethod
    def get_earnings_calendar(self, ticker: str, lookahead_days: int) -> List[Dict]:
        """Fetches upcoming earnings events."""
        pass

    @abstractmethod
    def get_news(self, ticker: str, lookback_days: int) -> List[Dict]:
        """Fetches recent news articles."""
        pass

    @abstractmethod
    def get_expiry_dates(self, ticker: str) -> List[date]:
        """Fetches available option expiry dates."""
        pass

    @abstractmethod
    def get_option_chain(self, ticker: str, expiry_date: date) -> pd.DataFrame:
        """Fetches the option chain for a given expiry."""
        pass

    @abstractmethod
    def get_index_levels(self, indices: List[str]) -> Dict[str, float]:
        """Fetches the current level of specified market indices (e.g., VIX)."""
        pass

    @abstractmethod
    def get_current_underlying_price(self, ticker: str) -> float:
        """Fetches the current price of the underlying stock."""
        pass


class PolygonDataSource(DataSource):
    """Data source implementation that fetches live data from Polygon.io."""

    def __init__(self):
        self.client = RESTClient(POLYGON_API_KEY)
        print("PolygonDataSource initialized.")

    def get_daily_prices(self, ticker: str, start_date: date, end_date: date) -> pd.DataFrame:
        print(f"Polygon: Fetching daily prices for {ticker} from {start_date} to {end_date}...")
        # In a real implementation, we would call self.client.get_aggs(...)
        # For now, returning placeholder data.
        return pd.DataFrame({
            'close': [100, 101, 102, 103, 104]
        }, index=pd.to_datetime([start_date + timedelta(days=i) for i in range(5)]))

    def get_current_iv(self, ticker: str) -> float:
        print(f"Polygon: Fetching current IV for {ticker}...")
        # This is a complex calculation involving fetching option chains. Placeholder for now.
        return 35.5

    def get_historical_iv(self, ticker: str, start_date: date, end_date: date) -> pd.Series:
        print(f"Polygon: Fetching historical IV for {ticker} from {start_date} to {end_date}...")
        # Polygon does not have a direct endpoint for historical IV30.
        # This would require a custom implementation. Placeholder for now.
        return pd.Series([30.1, 32.5, 35.5], index=pd.to_datetime([end_date - timedelta(days=2), end_date - timedelta(days=1), end_date]))

    def get_earnings_calendar(self, ticker: str, lookahead_days: int) -> List[Dict]:
        print(f"Polygon: Fetching earnings calendar for {ticker}...")
        # Placeholder for Polygon API call for earnings.
        # In a real scenario, you'd query for events in the next `lookahead_days`.
        return [] # Return empty list to simulate no upcoming events

    def get_news(self, ticker: str, lookback_days: int) -> List[Dict]:
        print(f"Polygon: Fetching news for {ticker}...")
        # Placeholder for NewsAPI or other provider.
        return [
            {"title": "Stock Hits All-Time High", "summary": "A great day for the company."},
            {"title": "New Product Announcement", "summary": "A new revolutionary product is coming."},
        ]

    def get_expiry_dates(self, ticker: str) -> List[date]:
        print(f"Polygon: Fetching expiry dates for {ticker}...")
        # Placeholder for Polygon API call.
        return [date.today() + timedelta(days=30), date.today() + timedelta(days=60)]

    def get_option_chain(self, ticker: str, expiry_date: date) -> pd.DataFrame:
        print(f"Polygon: Fetching option chain for {ticker} on {expiry_date}...")
        # Placeholder for Polygon API call.
        return pd.DataFrame() # Return empty dataframe for now

    def get_index_levels(self, indices: List[str]) -> Dict[str, float]:
        print(f"Polygon: Fetching index levels for {indices}...")
        # Placeholder for Polygon API call.
        return {"VIX": 15.0} # Simulate a normal market environment

    def get_current_underlying_price(self, ticker: str) -> float:
        print(f"Polygon: Fetching current price for {ticker}...")
        # Placeholder for Polygon API call.
        return 190.0


class BacktestDataSource(DataSource):
    """Data source that reads from a historical data DataFrame for backtesting."""

    def __init__(self, historical_data: pd.DataFrame, current_timestamp: date):
        self.data = historical_data
        self.timestamp = pd.to_datetime(current_timestamp)
        print(f"BacktestDataSource initialized for {self.timestamp.date()}.")

    def get_daily_prices(self, ticker: str, start_date: date, end_date: date) -> pd.DataFrame:
        """Slices the main DataFrame to get historical prices up to the current backtest time."""
        # This is a simplified implementation. A real one would be more careful with date ranges.
        prices = self.data.loc[(self.data.index.get_level_values('symbol') == ticker) &
                               (self.data.index.get_level_values('timestamp') <= self.timestamp), 'close']
        return prices.to_frame()

    def get_current_iv(self, ticker: str) -> float:
        """Gets the IV for the ticker at the current backtest timestamp."""
        return self.data.loc[(self.timestamp, ticker), 'iv30']

    def get_historical_iv(self, ticker: str, start_date: date, end_date: date) -> pd.Series:
        """Slices the main DataFrame to get a history of IVs."""
        # This is a simplified implementation.
        ivs = self.data.loc[(self.data.index.get_level_values('symbol') == ticker) &
                            (self.data.index.get_level_values('timestamp') <= self.timestamp), 'iv30']
        return ivs

    def get_earnings_calendar(self, ticker: str, lookahead_days: int) -> List[Dict]:
        """
        Simulates fetching earnings data from a pre-loaded calendar file.
        For simplicity, this placeholder will return a hardcoded event for a specific ticker.
        """
        print(f"Backtest: Checking earnings calendar for {ticker}...")
        # In a real backtest, we would load a dummy calendar file.
        # Let's simulate that SPY has an earning event soon.
        if ticker == 'SPY':
            return [{'report_date': self.timestamp.date() + timedelta(days=3)}]
        return []

    def get_news(self, ticker: str, lookback_days: int) -> List[Dict]:
        """
        Simulates fetching news from a pre-loaded news file.
        """
        print(f"Backtest: Fetching news for {ticker}...")
        # In a real backtest, we would load a dummy news file.
        # Let's simulate some generic news for AAPL.
        if ticker == 'AAPL':
            return [
                {"title": "AAPL Announces New Vision Pro 2", "summary": "Analysts are bullish."},
                {"title": "Regulatory Inquiry in Europe", "summary": "Potential fines discussed."},
            ]
        return [{"title": "No major news", "summary": "Market is quiet."}]

    def get_expiry_dates(self, ticker: str) -> List[date]:
        """Simulates fetching expiry dates."""
        print(f"Backtest: Getting expiry dates for {ticker}...")
        # Return a date that is within the 21-45 DTE range from our scan date
        return [self.timestamp.date() + timedelta(days=35)]

    def get_option_chain(self, ticker: str, expiry_date: date) -> pd.DataFrame:
        """
        Simulates fetching an option chain. Returns a hardcoded DataFrame
        for testing the trade logic.
        """
        print(f"Backtest: Getting option chain for {ticker} on {expiry_date}...")
        # In a real backtest, this would come from a data file.
        # This data is structured to test the delta selection logic.
        data = {
            'strike_price': [170, 175, 180, 185, 190, 195, 200, 205, 210],
            'option_type': ['put'] * 4 + ['call'] * 5,
            'delta': [0.10, 0.16, 0.25, 0.40, -0.45, -0.30, -0.15, -0.09, -0.05],
            'mid_price': [0.5, 0.8, 1.2, 2.0, 2.1, 1.5, 0.75, 0.4, 0.2]
        }
        return pd.DataFrame(data)

    def get_index_levels(self, indices: List[str]) -> Dict[str, float]:
        """Simulates fetching index levels from the main historical data file."""
        print(f"Backtest: Getting index levels for {indices}...")
        # This assumes VIX data is in the main DataFrame, indexed by timestamp but not symbol.
        # A more robust way is to have a separate index data file.
        try:
            # We look for 'VIX' in the 'symbol' column of the original data.
            vix_level = self.data.loc[(self.data.index.get_level_values('timestamp') == self.timestamp) &
                                      (self.data.index.get_level_values('symbol') == 'VIX'), 'close'].iloc[0]
            return {"VIX": vix_level}
        except IndexError:
            # Return a default if VIX data is not available for the day
            return {"VIX": 15.0}

    def get_current_underlying_price(self, ticker: str) -> float:
        """Simulates fetching the current underlying price from the historical data."""
        try:
            return self.data.loc[(self.timestamp, ticker), 'close']
        except KeyError:
            print(f"Warning: Could not find closing price for {ticker} on {self.timestamp.date()}. Returning 0.")
            return 0.0
