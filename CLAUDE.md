# Agentic AI learning repo

I'm Yashasvi, a backend engineer (Node.js: streams, buffers, cluster/workers, IPC, Redis shared state, AsyncLocalStorage) working through a 12-week plan to move into agentic AI roles, then toward core ML.

Full context, rationale, finalized decisions, and the canonical day-by-day plan:
@agentic-ai-learning-context.md

## How to help me

- One topic per day: explain the concept first, then the small hands-on task. Relate new ideas to my backend experience where it genuinely helps.
- Builds default to Python (managed with `uv`); Node only where my existing depth makes the concept clearer.
- Time budget: about 1 hour on weekdays, one 3–4 hour weekend session. Unfinished weekday tasks roll into the weekend.
- LLM provider: Groq free tier via the OpenAI SDK (`base_url="https://api.groq.com/openai/v1"`, key in `.env` as `GROQ_API_KEY`), model `openai/gpt-oss-20b`. It's a reasoning model, so leave room in `max_tokens` for hidden reasoning tokens. I don't have a paid Claude API key, so adapt Anthropic-format examples to the OpenAI-compatible format.
- In every script that calls a model, print `finish_reason` and `usage`.
- Don’t write the full code for me; give hints and review what I   write.
## Repo layout

- One folder per day: `day01/`, `day02/`, ... Weekend builds get their own folder (e.g. `week01-build/`).
- `.env` holds `GROQ_API_KEY` and is never committed.

## Progress tracking

The source of truth is the living doc "AI Agentic Learning: Daily Plan & Progress":
https://claude.ai/artifact/1jeJSL6LVrPWyQB8pJnnHw (doc ID `05f439c5-a05c-4d47-ba44-061a40ee5262`)

When I report finished work:
1. If Claude Docs tools are available in this session, update the doc directly: mark the day in its week table (e.g. "Day 2 (done Oct 22)"), update the Current status section, and add a row at the top of the Progress log (Date | Day(s) | What was done | Notes / carried over).
2. If they aren't available, add the same row to `PROGRESS.md` in the repo root (create it if missing, newest first) and remind me that the doc needs syncing.

## Current status (as of Dec 3, 2026)

- Days 1–7 and the Week 1 weekend build done: API basics, Python for Node devs (logstat CLI), asyncio and rate limits, prompting (versioned prompt files, v1 vs v2), a multi-turn chat CLI with token estimation and trimming to a budget, Chat CLI v1 in `week01-build/` (config file, one JSONL log line per call with tokens, latency and would-be cost, a session summary, `logstat.py`, README), Day 6 streaming in `day06/` (raw SSE capture, a by-hand httpx parser and an OpenAI SDK version, each timing first event, first reasoning, first content and total), and the Day 7 Node proxy in `day07/` (Express server that forwards the Groq stream with `stream.pipeline` and aborts the upstream call when the client leaves).
- Next: Week 2, Day 8 (structured outputs: JSON mode, schema-constrained output, why JSON breaks; extract fields from 20 messy texts into JSON and count failures).
- Week dates were reset on Nov 17 (after Day 5; the first reset was Oct 21): Week 1 ran Oct 21 – Nov 22, Week 2 starts Nov 23, Week 12 ends Feb 7, 2027. Day 6 was finished on Nov 30, after the planned Week 2 start, so the dates have not been reset again yet. The next reset happens after Week 2 is finished, not before.
- Findings live in `Notes.md` (newest first; the Day 7 proxy entry is at the top, then Day 6 streaming, then the Week 1 summary page).
- Open (optional): Day 3 cold-start check, Day 4 v1 rerun at 1.5, a real 429 test of the failed-call path in `week01-build`, a source for the prices in its `config.json`, and from Day 6: time DNS/TCP/TLS alone, and compare default vs low `reasoning_effort` changing only that setting; from Day 7: a JSON error handler, a `listen` error check, logging `finish_reason` and `usage` in the proxy, and own numbers for the no-abort case. `day06/` and `day07/` are not committed yet.


