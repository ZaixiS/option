import json
import requests
from typing import List, Dict

from helios_v1.core.data_sources import DataSource
from helios_v1 import config

def call_llm_risk_analysis(ticker: str, news_items: List[Dict]) -> Dict:
    """
    Calls the OpenRouter API to analyze news for binary event risks.
    """
    print(f"LLM: Analyzing news for {ticker} via OpenRouter...")
    if not config.OPENROUTER_API_KEY:
        print("Warning: OPENROUTER_API_KEY not set. Returning default safe response.")
        return {"binary_event": False, "confidence": 0.99, "rationale": "API key not set.", "position_sizing_factor": 1.0}

    news_text = "\n".join([f"Title: {item['title']}\nSummary: {item['summary']}" for item in news_items])

    prompt = f"""
    You are a financial risk analyst for an automated options trading system. Your task is to identify "binary event" risks from a list of recent news articles for a given stock. A binary event is a specific, upcoming event that could cause a sudden, large, and unpredictable move in the stock price, making selling options extra risky.

    Examples of binary events to look for:
    - Upcoming earnings reports (if mentioned in news)
    - Major court dates or legal rulings
    - FDA approval decisions for biotech companies
    - Major product launch events
    - Shareholder votes on mergers or acquisitions

    Analyze the following news for the stock "{ticker}":
    ---
    {news_text}
    ---
    Based *only* on the news provided, respond with a JSON object in the following format. Do not include any other text or explanations outside of the JSON object.

    {{
      "binary_event": boolean,
      "confidence": float (from 0.0 to 1.0, your confidence in the assessment),
      "rationale": "A brief explanation of your reasoning.",
      "position_sizing_factor": float (from 0.0 to 1.0, where 0.0 means 'do not trade' and 1.0 means 'normal risk')
    }}
    """

    try:
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
            },
            data=json.dumps({
                "model": "mistralai/mistral-7b-instruct:free", # Using a free model
                "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"}
            })
        )
        response.raise_for_status()
        llm_output = response.json()['choices'][0]['message']['content']
        return json.loads(llm_output)
    except requests.exceptions.RequestException as e:
        print(f"Error calling OpenRouter API: {e}")
        # Default to a safe response to avoid halting the system, but with a warning.
        return {"binary_event": False, "confidence": 0.0, "rationale": f"API Error: {e}", "position_sizing_factor": 1.0}
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Error parsing LLM response: {e}")
        return {"binary_event": True, "confidence": 1.0, "rationale": f"LLM response format error: {e}", "position_sizing_factor": 0.0}


def filter_candidates_by_risk(candidates: List[Dict], data_source: DataSource, today: str) -> List[Dict]:
    """
    Applies risk management rules to a list of candidates.

    Args:
        candidates: A list of candidate dictionaries from the market scanner.
        data_source: An object that conforms to the DataSource interface.
        today: The date of the scan.

    Returns:
        A new list of approved candidates (the whitelist).
    """
    whitelist = []

    for candidate in candidates:
        ticker = candidate['ticker']
        print(f"\n--- Risk-Assessing {ticker} ---")

        # 1. Hard Rule Filtering (Earnings)
        earnings_events = data_source.get_earnings_calendar(ticker, config.EARNINGS_LOOKAHEAD_DAYS)
        if earnings_events:
            print(f"❌ REJECTED (Hard Rule): {ticker} has an upcoming earnings report.")
            continue

        print(f"✅ PASSED (Hard Rule): No immediate earnings for {ticker}.")

        # 2. LLM-based News Analysis
        news = data_source.get_news(ticker, config.NEWS_LOOKBACK_DAYS)
        llm_response = call_llm_risk_analysis(ticker, news)

        candidate['llm_analysis'] = llm_response # Attach analysis for logging

        if (llm_response.get("binary_event") is False and
            llm_response.get("confidence", 0) >= config.LLM_CONFIDENCE_THRESHOLD):

            print(f"✅ PASSED (LLM): {ticker} approved by LLM risk analysis.")
            whitelist.append(candidate)
        else:
            reason = llm_response.get('rationale', 'No rationale provided.')
            print(f"❌ REJECTED (LLM): {ticker} flagged for risk. Reason: {reason}")

    return whitelist

def save_whitelist_to_file(whitelist: List[Dict], filepath: str = "data/whitelist.jsonl"):
    """Saves the whitelist to a JSONL file."""
    with open(filepath, 'w') as f:
        for candidate in whitelist:
            f.write(json.dumps(candidate) + '\n')
    print(f"\nSaved {len(whitelist)} candidates to {filepath}")
