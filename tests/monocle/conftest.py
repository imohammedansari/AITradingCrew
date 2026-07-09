"""Pytest scaffold for the AI Trading Crew Monocle test suite.

Enables Monocle tracing, loads the repo `.env`, and exposes ``run_advisor_live``
-- the entry the live test uses to drive the Day Trader Advisor crew under
instrumentation using fixture summaries (model key only, no market-data keys).
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from monocle_apptrace import setup_monocle_telemetry

HERE = Path(__file__).resolve().parent
TRACES = HERE / "traces"
REPO_ROOT = HERE.parent.parent  # tests/monocle/ -> tests/ -> repo root

setup_monocle_telemetry(workflow_name="ai-trading-crew")
load_dotenv(REPO_ROOT / ".env")

# CrewAI ships its own ephemeral tracing that prompts interactively (a background
# input() thread). Disable it so the suite is non-interactive -- Monocle does the
# tracing here.
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")


def run_advisor_live(company_name: str = "Amazon") -> str:
    """Drive only the Day Trader Advisor crew, live, with fixture summaries.

    The advisor synthesizes pre-computed analyst summaries into a trading
    recommendation using the OpenRouter LLM only -- it makes no market-data API
    calls. The summaries are supplied as fixtures (the same ``kickoff`` inputs the
    pipeline builds from the analyst reports), so this live run needs just the
    model key, not the news / market / TimeGPT data keys.
    """
    from ai_trading_crew.config import AGENT_OUTPUTS_FOLDER
    from ai_trading_crew.crew import DayTraderAdvisorCrew
    from ai_trading_crew.utils.dates import get_today_str_no_min

    symbol = "AMZN"
    note = "no major catalysts; steady, mildly constructive setup"
    inputs = {
        "company_name": company_name,
        "news_summary": f"{company_name} news: {note}.",
        "sentiment_summary": f"{company_name} retail sentiment: mixed, leaning positive.",
        "technical_summary": f"{company_name} technicals: price above the 50-day MA; RSI ~55.",
        "fundamental_summary": f"{company_name} fundamentals: steady revenue growth, healthy margins.",
        "timegpt_summary": f"{company_name} forecast: modest upward drift over the next session.",
        "market_news_summary": "Market news: indices flat ahead of upcoming data.",
        "market_sentiment_summary": "Market sentiment: neutral.",
        "market_technical_summary": "Market technicals: SPY consolidating near recent highs.",
        "market_timegpt_summary": "Market forecast: range-bound near term.",
        "market_overview_summary": "Market overview: low volatility, no major risk events.",
    }

    # The advisor task writes its recommendation to a dated output file; ensure
    # the directory exists (CrewAI does not create it).
    out_dir = os.path.join(AGENT_OUTPUTS_FOLDER, get_today_str_no_min(), symbol)
    os.makedirs(out_dir, exist_ok=True)

    return str(DayTraderAdvisorCrew(symbol).crew().kickoff(inputs=inputs))
