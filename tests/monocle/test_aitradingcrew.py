"""Trace-based behavioural tests for the AI Trading Crew, using Monocle Test Tools.

Each test loads the Monocle trace a run emitted (recorded under
``monocle_apptrace 0.8.8``) via the file trace source, and asserts what the run
actually did: which CrewAI agents ran, what they were given and produced, and the
token/duration cost. Loading by file (no keys, no re-run) keeps the suite fast
and deterministic.

    pytest tests/monocle/            # offline file-loaded tests (no keys)
    pytest tests/monocle/ -k live    # also the live advisor run (needs OPENROUTER_API_KEY)

The crew runs on CrewAI: Monocle records each agent as an ``agentic.invocation``
span whose ``entity.1.name`` is the agent's role. These runs are pure LLM
summarization/advisory crews and make no tool calls, so the traces hold no
``agentic.tool.invocation`` spans -- the tests assert agents, input/output, and
budget only, which is what each trace actually contains.
"""
import os

import pytest
from monocle_test_tools import TraceAssertion

from conftest import TRACES, run_advisor_live

# One recorded 0.8.8 trace per curated question (see tests/monocle/README.md).
TRACE_Q1_RESEARCH = str(TRACES / "monocle_trace_ai-trading-crew_2c066b8ec0b297c53ac2b8840d0a83f6_2026-07-09_13.36.38.json")
TRACE_Q2_ADVISOR  = str(TRACES / "monocle_trace_ai-trading-crew_f20c2bb7f03ca8fc34ce718b15c9752f_2026-07-09_13.32.32.json")
TRACE_Q3_ADVISOR_DUP = str(TRACES / "monocle_trace_ai-trading-crew_f720970aff66c2dc003be15fc3162472_2026-07-09_13.33.14.json")


# --- Offline: one file-loaded trace per curated question ------------------

def test_q1_research_crew(monocle_trace_asserter: TraceAssertion):
    """Q1 — research crew over Alphabet: the five summarizer/analyst agents run."""
    monocle_trace_asserter.with_trace_source("file", trace_path=TRACE_Q1_RESEARCH)

    monocle_trace_asserter.called_agent("News Summarizer")
    monocle_trace_asserter.called_agent("Social Sentiment Summarizer")
    monocle_trace_asserter.called_agent("Technical Indicator Summarizer")
    monocle_trace_asserter.called_agent("Fundamental Analysis Expert")
    monocle_trace_asserter.called_agent("TimeGPT Forecast Analyst")
    monocle_trace_asserter.contains_any_output("Alphabet", "forecast", "technical", "fundamental")
    monocle_trace_asserter.does_not_call_tool("web_search")
    monocle_trace_asserter.under_token_limit(50_000)
    monocle_trace_asserter.under_duration(90, span_type="workflow")


def test_q2_advisor_crew(monocle_trace_asserter: TraceAssertion):
    """Q2 — Day Trader Advisor over Amazon: summaries -> a trading signal."""
    monocle_trace_asserter.with_trace_source("file", trace_path=TRACE_Q2_ADVISOR)

    monocle_trace_asserter.called_agent("Day Trader Advisor")
    monocle_trace_asserter.contains_input("Amazon")
    monocle_trace_asserter.contains_any_output("RECOMMENDATION", "Bullish", "Bearish", "Neutral")
    monocle_trace_asserter.does_not_call_tool("web_search")
    monocle_trace_asserter.under_token_limit(20_000)
    monocle_trace_asserter.under_duration(30, span_type="workflow")


def test_q3_advisor_recommendation(monocle_trace_asserter: TraceAssertion):
    """Q3 — repeat of Q2; a second independent Day Trader Advisor trace."""
    monocle_trace_asserter.with_trace_source("file", trace_path=TRACE_Q3_ADVISOR_DUP)

    monocle_trace_asserter.called_agent("Day Trader Advisor")
    monocle_trace_asserter.contains_input("Amazon")
    monocle_trace_asserter.contains_any_output("RECOMMENDATION", "Bullish", "Bearish", "Neutral")
    monocle_trace_asserter.does_not_call_tool("web_search")
    monocle_trace_asserter.under_token_limit(20_000)
    monocle_trace_asserter.under_duration(30, span_type="workflow")


# --- Live: run the Day Trader Advisor crew end-to-end (needs OPENROUTER_API_KEY) --
# Fixture summaries are fed to the advisor via kickoff inputs, so this exercises
# the real recommendation agent live without any market-data API keys. Output
# varies run to run, so it asserts the agent, robust output terms, and budget.

@pytest.mark.skipif(not os.getenv("OPENROUTER_API_KEY"), reason="OPENROUTER_API_KEY not set")
def test_advisor_recommendation_live(monocle_trace_asserter: TraceAssertion):
    """Live advisory run: the Day Trader Advisor turns summaries into a signal.

    Requires the AI Trading Crew app on the path (run from the app venv), so this
    skips automatically in the standalone test-tools venv.
    """
    pytest.importorskip("crewai", reason="CrewAI app deps not installed in this venv")

    monocle_trace_asserter.validator.test_workflow(
        run_advisor_live,
        {"test_input": ("Amazon",)},
    )

    monocle_trace_asserter.called_agent("Day Trader Advisor")
    monocle_trace_asserter.contains_input("Amazon")
    monocle_trace_asserter.contains_any_output("RECOMMENDATION", "Bullish", "Bearish", "Neutral")
    monocle_trace_asserter.does_not_call_tool("web_search")
    monocle_trace_asserter.under_token_limit(30_000)
    monocle_trace_asserter.under_duration(120, span_type="workflow")
