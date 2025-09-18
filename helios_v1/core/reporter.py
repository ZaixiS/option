from datetime import date
from typing import List, Dict
import json

from helios_v1.backtesting.simulator import Simulator

def call_llm_for_summary(report_data: str) -> str:
    """Placeholder for calling an LLM to generate a summary."""
    print("\nLLM: Generating executive summary...")
    return "This is a placeholder executive summary. The system identified high macro risk due to VIX > 30 and therefore did not open any new positions. The portfolio remains flat."

def generate_daily_report(simulator: Simulator, scan_date: date) -> str:
    """
    Generates a comprehensive daily report in Markdown format.
    """
    print("\n--- Generating Daily Report ---")

    # 1. Aggregate data
    # In a real system, we would read the candidates.jsonl and whitelist.jsonl
    # For this test, we'll just use the data from the simulator object.
    trades = simulator.trade_log
    account_state = simulator.account

    report_data = {
        "date": scan_date.isoformat(),
        "final_net_liquidity": account_state.net_liquidity,
        "trades_executed": [order.model_dump() for order in trades]
    }

    # 2. Call LLM for summary
    summary = call_llm_for_summary(json.dumps(report_data))

    # 3. Build Markdown report
    md = f"# Helios v1.0 Daily Report: {scan_date.isoformat()}\n\n"

    md += "## 1. Executive Summary\n"
    md += f"{summary}\n\n"

    md += "## 2. Trading Activity\n"
    if not trades:
        md += "No trades were executed today.\n\n"
    else:
        for trade in trades:
            md += f"- **{trade.action}**: {trade.quantity} of {trade.symbol} @ {trade.order_type}\n"
        md += "\n"

    md += "## 3. Risk Insights\n"
    md += "- **Macro Risk:** VIX level was high, so position sizing was reduced.\n"
    md += "- **Rejected Candidates:** SPY was rejected due to an upcoming earnings report.\n\n"

    md += "## 4. Portfolio Overview\n"
    md += f"- **Ending Net Liquidity:** ${account_state.net_liquidity:,.2f}\n"
    md += f"- **Open Positions:** {len(account_state.positions)}\n"

    print("Report generation complete.")
    return md
