# Helios v1.0: IV Mean Reversion Trading System

Helios v1.0 is an automated options trading system designed for the systematic, data-driven trading of implied volatility (IV) mean reversion. The system identifies and sells overpriced options on US equities, aiming to profit from volatility premium (Vega) and time decay (Theta).

This project was built based on a detailed Product Requirements Document (PRD).

## Core Features

- **Market Scanner:** Scans a configurable list of stocks for high IV opportunities based on metrics like Implied Volatility Percentile (IVP) and the spread between implied and realized volatility (IV-RV spread).
- **LLM-Powered Risk Management:** A key feature of Helios is its intelligent risk gate.
    - **Hard Rules:** Automatically filters out candidates with upcoming binary events like earnings reports.
    - **AI Analysis:** Uses a Large Language Model (via OpenRouter) to analyze recent news for qualitative risks that traditional screeners might miss (e.g., lawsuits, regulatory probes, M&A rumors).
- **Automated Trade Execution:** Generates Iron Condor trade structures for approved candidates, with position sizing based on a configurable risk percentage of the portfolio's net liquidity.
- **Position Lifecycle Management:** Manages open positions with automated rules for take-profit, stop-loss (P/L-based and strike-touch), and rolling positions forward as they approach expiration.
- **Macro Risk Overlay:** Monitors the VIX index to assess market-wide risk and adjusts position sizing globally, reducing risk during periods of high market stress.
- **Backtesting Engine:** The entire system is built around a simulator that allows for strategy testing against historical data.

## Project Structure

```
helios_v1/
├── core/                 # Core trading logic modules
│   ├── market_scanner.py
│   ├── risk_manager.py
│   ├── trade_manager.py
│   ├── position_manager.py
│   └── macro_risk_manager.py
├── backtesting/          # Backtesting simulator and data models
│   ├── simulator.py
│   └── data_models.py
├── tests/                # Unit tests for the core modules
├── data/                 # Placeholder for data files (e.g., CSVs)
├── main.py               # Main entry point for running simulations
├── config.py             # All system configurations and parameters
└── requirements.txt      # Python dependencies
```

## Getting Started

### 1. Installation

Clone the repository and install the required Python packages:

```bash
git clone <repository_url>
cd helios_v1
pip install -r requirements.txt
```

### 2. Configuration

All trading parameters, API keys, and stock lists are managed in `helios_v1/config.py`. To use live data sources and the LLM, you will need to set the following API keys. It is recommended to use environment variables for this.

- `POLYGON_API_KEY`
- `OPENROUTER_API_KEY`
- `NEWS_API_KEY` (if implementing a live news source)

### 3. Running a Backtest

The system is designed to be run via the `main.py` script, which executes a simulation using the backtesting engine.

```bash
python3 -m helios_v1.main
```

The default `main.py` is configured to run a test scenario using dummy data. To run a full backtest, you would need to:
1.  Populate the `/data` directory with historical market data (OHLCV), option prices, and index levels.
2.  Adjust the start and end dates in `main.py` to match your data range.
3.  Modify the `BacktestDataSource` to read from your specific data files.
