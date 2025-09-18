import os
from dotenv import load_dotenv

# Load environment variables from a .env file if it exists
# This is useful for keeping secrets out of the code
load_dotenv()

# --- API KEYS ---
# It's highly recommended to use environment variables for security.
# The system will use the provided default key if the environment variable is not set.
POLYGON_API_KEY = os.getenv("POLYGON_API_KEY", "pGfJfg7m5nmpx5vCltZ2cNwLJ266LX8T")
ALPACA_API_KEY = os.getenv("ALPACA_API_KEY")
ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")


# --- TRADING PARAMETERS ---
# Feature 1: Market Scanning
CANDIDATE_STOCKS = ["SPY", "QQQ", "IWM", "AAPL", "MSFT", "GOOG", "AMZN", "TSLA"]
IVP_THRESHOLD = 0.80
IV_SPREAD_THRESHOLD = 6.0  # IV30 – RV20
BID_ASK_SPREAD_PCT_THRESHOLD = 2.0  # In percent

# Feature 2: LLM Risk Gate
NEWS_LOOKBACK_DAYS = 7
EARNINGS_LOOKAHEAD_DAYS = 5
LLM_CONFIDENCE_THRESHOLD = 0.85

# Feature 3: Trade Execution
DELTA_TARGET = 0.15
WING_STD_DEV_FACTOR = 1.3
MIN_DTE = 21  # Days to Expiration
MAX_DTE = 45  # Days to Expiration
MAX_LOSS_PERCENT_OF_NET_LIQ = 0.007  # 0.7%
ORDER_TIMEOUT_SECONDS = 60

# Feature 4: Position Management
TAKE_PROFIT_TARGET_PERCENT = 0.40  # 40% of credit received
STOP_LOSS_TARGET_PERCENT = 2.50  # 250% of credit received
ROLL_DTE_TRIGGER = 21

# Feature 5: Macro Risk
VIX_TERM_STRUCTURE_INVERTED_THRESHOLD = True  # Or a specific value
MACRO_RISK_ON_POSITION_SIZING_FACTOR = 0.5  # Halve the size
