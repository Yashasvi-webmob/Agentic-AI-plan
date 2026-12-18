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
- Don’t write the full code for me; give hints and review what I write. Exception: when I explicitly ask for snippets or a whole function (e.g. "give me the whole main"), give working code, with a short explanation of each part.
- When I ask "what does this do" or "explain simply", answer once, plainly and briefly, before going back to the task.
- Before a long or rate-limited run (many model calls), review the script first, and suggest a small test run (e.g. the first 3 inputs).
- I commit and push myself. Don't commit unless I ask; just tell me what is uncommitted.

## Standing instructions

When I give a standing instruction ("from now on", "always", a rule for how to help) or make a decision about the plan (pace, deadline, scope), write it into this file, in the section it belongs to. Don't keep it only in Claude's local memory folder: that folder stays on one machine, and I work on more than one.

## Repo layout

- One folder per day: `day01/`, `day02/`, ... Weekend builds get their own folder (e.g. `week01-build/`).
- `.env` holds `GROQ_API_KEY` and is never committed. One `.env` in the repo root is enough: `load_dotenv()` searches upward from the script's folder. (`day08/` and `day09/` also have their own copies.)
- Setup on a new machine is in `README.md`.

## Progress tracking

The source of truth is the living doc "AI Agentic Learning: Daily Plan & Progress".

**Account move (Dec 18, 2026):** the original doc (https://claude.ai/artifact/1jeJSL6LVrPWyQB8pJnnHw, doc ID `05f439c5-a05c-4d47-ba44-061a40ee5262`) was on my old office Claude account, which I no longer have access to. A full Markdown copy as of Dec 18 is in `living-doc-snapshot.md` (rev 75, all week tables and the whole Progress log). On the new account: if no doc link is listed below, recreate the doc from `living-doc-snapshot.md` (same structure and content, not from scratch), then replace this paragraph with the new link and doc ID.

New doc link: _(not created yet)_

When I report finished work:
1. If Claude Docs tools are available in this session, update the doc directly: mark the day in its week table (e.g. "Day 2 (done Oct 22)"), update the Current status section, and add a row at the top of the Progress log (Date | Day(s) | What was done | Notes / carried over).
2. If they aren't available, add the same row to `PROGRESS.md` in the repo root (create it if missing, newest first) and remind me that the doc needs syncing.
3. Pace check, every time. The goal is to finish the whole roadmap by **Apr 30, 2027** at the latest, covering at least 80% of it. Count units (60 weekdays + 12 weekend builds = 72) from the Progress log dates and report:
   - units done and remaining;
   - the rate over the last 3 weeks and overall since Oct 21, 2026;
   - the projected finish at the 3-week rate, and the rate needed to finish by Apr 30;
   - whether that's on track, plus one concrete fix if it isn't.

   Put one "Pace" line in the doc's Current status (or in `PROGRESS.md`), and give a sentence or two in chat. Baseline on Dec 7, 2026: 8/72 done, 1.33 units/week, projected finish about Nov 2027; needs about 3.3/week for full scope or 2.7/week for 80%.

   The Apr 30 deadline was set by me on Dec 7, 2026. Less than full scope is acceptable; missing the date is not. If the projection passes Apr 30, propose cuts or compressions before letting it slip. When I commit to a target (e.g. "Days 9–14 by Friday"), note it in Current status and check it at the next progress report.

   Why days ran long before Dec 7: depth beyond the task (extra experiment variants, test copies, long notes and log rows) and optional "open" items; each topic took 3–7 calendar days, plus an 18-day pause (Oct 30 – Nov 16). The rules below are the fix.

## Keeping days to about an hour

- Split each day's task into **Core** (must do, fits about 1 hour) and **Stretch** (optional, skip it when time runs out). The day is done when Core works and Notes.md has 3–5 bullets.
- No extra experiment variants or reruns beyond Core unless I ask. Optional ideas go on a single backlog, not into "carried over".
- Keep Progress log cells to about 2 sentences.
- Compress topics that overlap my backend experience (backoff/idempotency, contextvars, queues, Redis state, notes-only days) to a short concept check plus the core task.

## Current status (as of Dec 16, 2026)

- Days 1–9 and the Week 1 weekend build done: API basics, Python for Node devs (logstat CLI), asyncio and rate limits, prompting (versioned prompt files, v1 vs v2), a multi-turn chat CLI with token estimation and trimming to a budget, Chat CLI v1 in `week01-build/` (config file, one JSONL log line per call with tokens, latency and would-be cost, a session summary, `logstat.py`, README), Day 6 streaming in `day06/` (raw SSE capture, a by-hand httpx parser and an OpenAI SDK version), the Day 7 Node proxy in `day07/` (Express server that forwards the Groq stream with `stream.pipeline` and aborts the upstream call when the client leaves), the Day 8 structured-output extractor in `day08/` (`extract.py --mode prompt|schema` over 19 messy incident messages), and the Day 9 validate-then-retry extractor in `day09/` (`models.py` with a Pydantic `Incident` model; `extract_retry.py [N]` feeds validation errors back for up to 3 attempts and logs each attempt to `attempts.jsonl`).
- Day 8 results: prompt mode 5 ok / 14 not_json (13 were valid JSON inside code fences), schema mode 17 ok / 2 api_error. Groq's `json_schema` with gpt-oss-20b checks the finished output and returns a 400 `json_validate_failed`; it does not constrain tokens.
- Day 9 results: 7 ok first try, 12 ok on the second, 0 gave up; all 12 failures were invalid JSON at line 1 (most likely fences), none failed a field check. Retries added 56% to the tokens. `attempts.jsonl` doesn't keep the reply text yet.
- Day 10 done Dec 16 (compressed): `day10/call_retry.py`, a generic `call_with_retry` (backoff with full jitter, `retry_after` first, 400s not retried) tested on a fake flaky API. Synced to the doc on Dec 16.
- Next: Day 11 (one calculator tool, full round trip). Then Days 12–14, and the Week 2 build (FastAPI extractor service, reusing `day09/models.py`) at the weekend.
- Pace (Dec 16): 11/72 units done, about 1.67 units/week over the last 3 weeks, 1.38 since Oct 21, projected finish about Sep 2027; needs about 3.2/week (full) or 2.4/week (80%) to finish by Apr 30, 2027. Plan (Yashasvi, Dec 14): Days 9–14 by Fri Dec 18, then the Week 2 build at the weekend; Day 9 done Dec 15. Target (Yashasvi, Dec 16): Day 11 done by midnight Dec 16.
- Week dates were reset on Nov 17 (after Day 5; the first reset was Oct 21): Week 1 ran Oct 21 – Nov 22, Week 2 starts Nov 23, Week 12 ends Feb 7, 2027. The next reset happens after Week 2 is finished, not before.
- Findings live in `Notes.md` (newest first; Day 10 at the top, then Day 9, then Day 8, Day 7, Day 6, then the Week 1 summary page).
- Optional backlog: Day 3 cold-start check, Day 4 v1 rerun at 1.5, a real 429 test of the failed-call path in `week01-build`, a source for the prices in its `config.json`; Day 6: time DNS/TCP/TLS alone, compare default vs low `reasoning_effort`; Day 7: a JSON error handler, a `listen` error check, logging `finish_reason` and `usage` in the proxy, own numbers for the no-abort case; Day 8: strip code fences and recount prompt mode; Day 9: log the reply text in `attempts.jsonl`, schema mode with retries on `json_validate_failed`; Day 10: wrap a real Groq call with `call_with_retry` (`real_call.py`, `max_retries=0`, first 3 texts).
