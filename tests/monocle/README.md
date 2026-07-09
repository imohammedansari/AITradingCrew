# AI Trading Crew behavioural tests (Monocle Test Tools)

Trace-based tests that lock in the crew's behaviour. Monocle records each run as
a structured trace -- every CrewAI agent invocation, token usage, and timings --
and each test asserts against that trace: which agents ran, what they were given
and produced, and the token/duration cost. A later prompt, model, or crew change
that regresses the behaviour fails here.

Traces were captured under **`monocle_apptrace 0.8.8`** and are loaded by file
via the Test Tools file trace source (no keys, no re-run). The crew makes no tool
calls, so there are no `agentic.tool.invocation` spans -- tests assert agents,
input/output, and budget.

## Layout

- `test_aitradingcrew.py` — three offline file-loaded tests + one live test
- `conftest.py` — Monocle setup, `.env` loading, `run_advisor_live()`
- `traces/` — one recorded 0.8.8 trace per curated question
- `requirements.txt` — dependencies

## Tests

| Test | Scenario | What it shows |
|---|---|---|
| `test_q1_research_crew` | Research crew over Alphabet | the five summarizer/analyst agents ran; output + budget |
| `test_q2_advisor_crew` | Day Trader Advisor over Amazon | advisor agent, input/output, budget |
| `test_q3_advisor_recommendation` | Advisor over Amazon (repeat) | a second independent advisor trace |
| `test_advisor_recommendation_live` | The advisor, run live | end-to-end run, structure + budget only |

The research trace is captured by driving the summarizer crew with fixture
analyst data (the same `kickoff` inputs the pipeline builds), so it needs no
news / market / TimeGPT (Nixtla) data keys. The live advisor test likewise feeds
fixture summaries, so it needs only `OPENROUTER_API_KEY`.

## Run

```bash
pip install -r tests/monocle/requirements.txt   # monocle_test_tools==0.8.8

# offline file-loaded tests — no network, no keys
pytest tests/monocle/

# also run the live advisor path (needs OPENROUTER_API_KEY + the app importable)
pytest tests/monocle/ -k live
```

The live test `importorskip`s the app, so it skips automatically when run from a
venv that only has the Test Tools installed.

## Add your own test

1. Run the crew under Monocle and capture a trace of a run you're happy with
   (Monocle writes trace JSON to `.monocle/` by default).
2. Move it into `traces/` and load it with
   `monocle_trace_asserter.with_trace_source("file", trace_path=path)`.
3. Assert with the fluent API — `called_agent(...)`, `contains_input(...)`,
   `contains_any_output(...)`, `does_not_call_tool(...)`, `under_token_limit(...)`,
   `under_duration(..., span_type="workflow")` — then add it alongside the others.

## Evaluations (note)

Structural assertions are the coverage here. Local content evals are **not** wired
in this suite because, on `monocle_test_tools 0.8.8`, local evals do not compose
with file-loaded traces (declarative `test_spans[].eval` is silently ignored;
fluent `check_eval()` targets the Okahu eval-service signature). The Okahu eval
layer (needs `OKAHU_API_KEY`) remains an option for content grading.
