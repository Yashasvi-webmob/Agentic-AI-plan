# AI Agentic Learning: Daily Plan & Progress

2026-09-28 · Yashasvi

## Overview

Goal: in 12 weeks, go from backend engineer (Node.js) to someone who knows the daily work of agentic AI roles, then prep for those roles, then move toward core ML (inference/infra, then fine-tuning and training).

| Phase | When | Focus |
| --- | --- | --- |
| Month 1 | Weeks 1–4 | Raw LLM APIs, streaming, structured outputs, tool calling, basic RAG, Python on-ramp |
| Month 2 | Weeks 5–8 | Agent patterns, memory and state, observability, evals |
| Month 3 | Weeks 9–12 | Cost, latency, caching, guardrails, MCP, one polished project |
| Parallel track | From week 9 | Math, PyTorch, Karpathy's Zero to Hero |
| After week 12 | Ongoing | Role prep, then inference/infra, fine-tuning, training |

Starting strengths: streams, buffers, cluster/workers, IPC, Redis shared state, AsyncLocalStorage request-id propagation. Several builds reuse these on purpose (streaming proxies, Redis-backed agent state, trace propagation).

Learning style: one topic per day, concept first, then a small build where it adds real understanding. Builds default to Python; a few are in Node where your existing depth makes the concept clearer. Hands-on work uses a free Groq key with the OpenAI-compatible API, so Anthropic-specific examples get adapted to that format.

Time assumption: about 1 hour on weekdays, plus one longer weekend session (3–4 hours) for a build or review. Sunday is buffer. With 1-hour weekdays, aim to finish the concept and start the task; unfinished tasks roll into the weekend session.

## How to use this doc

Tell Claude in chat what you finished ("did Day 3, skipped the semaphore part") and Claude updates this doc. Three places change:

- **Current status** moves to your actual position.
- **Day tables** get the day marked, e.g. "Day 3 (done Oct 1)" or "Day 3 (partial)".
- **Progress log** gets a dated line with what was done, notes, and anything carried over.

The plan is a guide, not a contract. If a topic takes two days, the rest shifts; if something is already familiar, it gets compressed. Week date ranges are targets, reset on November 17, 2026 after Day 5 (original start: September 28; first reset October 21). Week 1 runs long to absorb the partial week and a two-week pause, and Weeks 6–7 fall over the year-end holidays, so expect some flex there.

## Current status

Days 1–10 and the Week 1 weekend build are done. Next up: **Week 2, Day 11** (tool calling: one calculator tool, full round trip on the raw API).

- Days completed: 10 of 60
- Provider: Groq free tier, OpenAI-compatible API, model `openai/gpt-oss-20b` (a reasoning model)
- Current build: Day 10 retry wrapper in day10/ (call_retry.py: a generic call_with_retry with exponential backoff, full jitter and retry_after first; 400s are not retried; tested on a fake flaky API). The Day 9 extractor is in day09/.
- Pace (Dec 16): 11 of 72 units done (60 days + 12 weekend builds), 61 left. 1.67 units/week over the last 3 weeks and 1.38 since Oct 21, which puts the finish around Sep 2027. Finishing by Apr 30, 2027 needs about 3.2 units/week for the full plan or 2.4 for 80%, so it is still off track. Plan: Days 11–14 by Fri Dec 18, then the Week 2 build at the weekend (Day 10 done Dec 16; target set Dec 16: Day 11 done by midnight tonight).
- Carried over: optional checks only (Day 3 cold-start check, Day 4 v1 rerun at 1.5, a real 429 test of the failed-call path, a source for the price used in the cost figure; Day 6: time DNS/TCP/TLS alone, and compare default vs low reasoning effort changing only that setting; Day 7: a JSON error handler, a listen error check, logging finish_reason and usage in the proxy, and own numbers for the no-abort case; Day 8: strip code fences and recount prompt mode; Day 9: log the reply text in attempts.jsonl, schema mode with retries on json_validate_failed; Day 10: wrap a real Groq call with call_with_retry, max_retries=0, first 3 texts)

## Month 1: LLM APIs, tools, and basic RAG

By the end of Month 1 you can call models directly, stream them, force valid JSON, run a tool-calling loop you wrote yourself, and answer questions over documents with citations. No frameworks this month.

### Week 1 (Oct 21 – Nov 22): Python on-ramp and first API calls

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 1 (done Oct 21) | How LLMs look from the API: tokens, context window, messages and roles, system prompt, temperature and top-p | Set up Python with uv, get an API key, make the same call with curl, raw httpx, and the official SDK |
| Day 2 (done Oct 26) | Python for Node devs: lists, dicts, comprehensions, f-strings, modules, type hints, pyproject | Port a small Node utility you know to Python |
| Day 3 (done Oct 26) | Python async vs the Node event loop: asyncio, await, gather, semaphores | Fire 10 concurrent LLM calls with a concurrency limit of 3; time it |
| Day 4 (done Oct 28) | Prompting basics: system prompts, few-shot examples, XML-tag delimiters, prompts as versioned code | CLI summarizer with prompt templates; compare output at 3 temperatures |
| Day 5 (done Nov 17) | Multi-turn chat: the API is stateless, you resend history; token counting and truncation | CLI chat that keeps history and trims to a token budget |
| Weekend (done Nov 23) | Review and build | Chat CLI v1: config file, per-call token and cost logging; write 1 page of notes on the week |

### Week 2 (Nov 23 – 29): Streaming and structured outputs

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 6 (done Nov 30) | Streaming: SSE, event types, deltas, why time-to-first-token matters | Parse the SSE stream by hand with httpx, then with the SDK |
| Day 7 (done Dec 3) | Streaming through a server: backpressure, client disconnects, cancelling upstream | Node proxy that streams model output to curl and aborts the upstream call when the client leaves |
| Day 8 (done Dec 14) | Structured outputs: JSON mode, schema-constrained output, why JSON breaks | Extract fields from 20 messy texts into JSON; count failures |
| Day 9 (done Dec 15) | Validation and repair: Pydantic (and Zod as the Node twin), retry with error feedback | Add a validate-then-retry loop; log every failure reason |
| Day 10 (done Dec 16) | Resilience: 429s, overload errors, timeouts, backoff with jitter, idempotency | Wrap your client with retries, timeouts, and simulated failures |
| Weekend | Build | Structured extractor service in FastAPI (learn FastAPI basics along the way) |

### Week 3 (Nov 30 – Dec 6): Tool calling

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 11 | Tool calling: tool schemas, the model requests, your code executes, you return results | One tool (calculator), full round trip with the raw API |
| Day 12 | The agent loop: repeat until the model stops asking for tools; max-iteration cap | Loop with 3 tools: calculator, read file, HTTP GET |
| Day 13 | Tool design: names, descriptions, argument schemas, error messages the model can act on, parallel calls | Write bad vs good tool descriptions and compare behavior on 10 prompts |
| Day 14 | Tool safety: timeouts, allowlists, confirmation before destructive actions | Add a human-approval step and per-tool timeouts |
| Day 15 | Streaming plus tools; token and cost accounting across a loop | Stream text and tool calls live; print a cost summary per run |
| Weekend | Build | Mini ops assistant: agent with tools over a local SQLite DB and Redis |

### Week 4 (Dec 7 – 13): Basic RAG

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 16 | Embeddings: what they encode, cosine similarity, dimensions, embedding models | Embed 50 sentences; nearest-neighbor search in numpy |
| Day 17 | Chunking and ingestion: size, overlap, structure-aware splits, metadata | Ingest a docs set (e.g. Node.js docs in markdown) into chunks with metadata |
| Day 18 | Vector stores: pgvector, Chroma, Redis vector search; HNSW at concept level | Store chunks in pgvector or Redis; query top-k |
| Day 19 | The RAG pipeline: retrieve, build prompt, answer with citations, say "I don't know" | Q&A CLI over the docs with source citations |
| Day 20 | Better retrieval: hybrid search (BM25 + vectors), reranking, query rewriting, recall@k | Write 15 question-answer pairs; measure recall@5 before and after hybrid search |
| Weekend | Month 1 wrap-up | Polish the RAG CLI into a repo with a README; write a 1-page Month 1 summary |

## Month 2: Agent patterns, memory, observability, evals

By the end of Month 2 you can pick the right agent pattern for a problem, keep agent state durable across crashes, trace every model and tool call, and prove with numbers whether a change made things better.

### Week 5 (Dec 14 – 20): Agent patterns

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 21 | Workflows vs agents; the core patterns: prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer (Anthropic's "Building effective agents") | Read and take notes; map each pattern to a backend analogy you already know |
| Day 22 | Prompt chaining and routing | Router that classifies a request and hands it to a specialized prompt |
| Day 23 | Parallelization and orchestrator-workers | Orchestrator splits a research task, runs workers concurrently, merges results |
| Day 24 | Evaluator-optimizer and reflection loops; stopping criteria | Writer + critic loop that stops on score or max rounds |
| Day 25 | Planning agents: ReAct, plan-and-execute; failure modes (loops, drift, overconfidence) | ReAct-style agent with a scratchpad and loop detection |
| Weekend | Framework survey | Rebuild one small agent in LangGraph and one agent SDK (OpenAI Agents SDK or Claude Agent SDK); compare with your from-scratch version |

### Week 6 (Dec 21 – 27): Memory and state

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 26 | Memory types: context window, scratchpad, long-term episodic and semantic memory, summaries | Notes plus a sketch of where each lives in a real system |
| Day 27 | Context management: sliding windows, rolling summaries, compaction | Add rolling summarization to your chat agent |
| Day 28 | Long-term memory: what to store, write policies, retrieval by embedding | Memory store in Redis or pgvector; agent reads and writes via tools |
| Day 29 | Durable agent state: checkpoints, resumability, state machines (LangGraph state, Temporal-style workflows) | Persist state to Redis after each step; kill the process mid-run and resume |
| Day 30 | Multi-user concurrency: session isolation, contextvars (Python's AsyncLocalStorage), locking shared state | Serve the agent from FastAPI with per-session state and request-id contextvars |
| Weekend | Build | Stateful research assistant with short- and long-term memory and crash recovery |

### Week 7 (Dec 28 – Jan 3): Observability

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 31 | Why agent tracing differs: nested spans for LLM and tool calls; OpenTelemetry GenAI conventions | Notes; map it to your request-id propagation experience |
| Day 32 | Manual instrumentation: spans with model, tokens, latency, cost attributes | Instrument your agent with OpenTelemetry; view traces in Jaeger |
| Day 33 | LLM observability tools: Langfuse, LangSmith, Arize Phoenix | Self-host Langfuse in Docker and send your agent's traces |
| Day 34 | Logging prompts safely: PII redaction, sampling, storage cost; debugging a bad trajectory | Diagnose 3 failed runs from traces alone; write down root causes |
| Day 35 | Metrics: tokens per request, cost per task, tool error rate, p50/p95 latency, time-to-first-token | Build a small dashboard in Langfuse or Grafana |
| Weekend | Write-up | Short note: "Tracing agents, explained for backend engineers" (portfolio material) |

### Week 8 (Jan 4 – 10): Evals

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 36 | Why vibes fail: golden datasets, offline vs online evals | Create a 30-case eval set for your RAG or agent |
| Day 37 | Graders: programmatic checks, LLM-as-judge with rubrics, pairwise comparison, judge bias | Write one programmatic grader and one LLM-judge grader |
| Day 38 | Agent evals: task success, tool-use correctness, step count, cost per task | Harness that runs the agent on every case and scores the trajectory |
| Day 39 | Eval tooling and CI: promptfoo, Braintrust, Inspect, Langfuse evals | Run your evals in GitHub Actions on every PR |
| Day 40 | Iterating with evals: error analysis, regressions, comparing prompts and models | Make 2 changes, compare scores, write up what moved and why |
| Weekend | Month 2 wrap-up | 1-page summary; pick the Month 3 polished project |

## Month 3: Production concerns, MCP, and the polished project

By the end of Month 3 you have one deployed, portfolio-grade agent with evals in CI, tracing, cost controls, caching, guardrails, and MCP integration. Weekends go to the project and the parallel track.

Suggested project (confirm or swap by the end of Week 8): an **incident/ops copilot** that answers from runbooks (RAG), pulls logs and metrics through MCP tools, and suggests next steps with approval gates. It plays directly to your backend background.

### Week 9 (Jan 11 – 17): Cost, latency, caching

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 41 | Cost model: input vs output tokens, model tiers, cost per task, routing to cheaper models | Cost report for your agent; route easy requests to a small model |
| Day 42 | Latency: time-to-first-token vs total, streaming UX, parallel tool calls | Break down latency by span from traces; cut p95 |
| Day 43 | Provider prompt caching; ordering prompts for cache hits | Turn on prompt caching; measure the cost and latency change |
| Day 44 | App-level caching: exact-match cache in Redis, semantic cache, invalidation | Semantic cache with a similarity threshold; measure hit rate and wrong-hit rate |
| Day 45 | Batch APIs, queues, rate limiting: BullMQ or Celery, concurrency control | Queue-backed workers for long-running agent jobs |
| Weekend | Project + parallel track | Scope the project (architecture sketch, eval plan); start the parallel track |

### Week 10 (Jan 18 – 24): Guardrails and security

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 46 | Threat model: direct and indirect prompt injection, data exfiltration, tool misuse; OWASP Top 10 for LLM apps | Attack your own RAG with poisoned documents |
| Day 47 | Input and output guardrails: classifiers, moderation, schema checks, allowlisted actions | Add input and output checks to your agent |
| Day 48 | Least privilege: scoped credentials, human-in-the-loop, sandboxed code execution | Run a code-execution tool inside a Docker sandbox |
| Day 49 | Reliability guardrails: step and budget caps, model fallbacks, graceful degradation | Add a per-task budget cap and a fallback model |
| Day 50 | Red-teaming as evals; PII handling in logs | Add injection and PII cases to your eval set |
| Weekend | Project + parallel track | Core agent loop and RAG for the project |

### Week 11 (Jan 25 – 31): MCP

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 51 | MCP concepts: hosts, clients, servers; tools, resources, prompts; stdio vs streamable HTTP | Connect an existing MCP server to Claude Desktop or Claude Code |
| Day 52 | Building an MCP server | Server exposing 2 backend tools (e.g. Redis stats, DB query); test with MCP Inspector |
| Day 53 | MCP from the client side: discovery, calling tools from your own agent | Your agent uses your MCP server |
| Day 54 | Remote MCP: HTTP transport, auth, security risks of third-party servers | Deploy the server remotely behind auth |
| Day 55 | The wider landscape: agent SDKs, computer use, agent-to-agent protocols | Wire MCP into the project |
| Weekend | Project + parallel track | Evals and tracing for the project |

### Week 12 (Feb 1 – 7): Polish and ship

| Day | Concept | Hands-on task |
| --- | --- | --- |
| Day 56 | Architecture and docs | Final architecture diagram and README |
| Day 57 | Quality | Evals running in CI with a pass threshold |
| Day 58 | Operations | Observability dashboard and cost-per-task report |
| Day 59 | Deployment | Deploy (Fly.io, Render, or a VPS); record a 3-minute demo |
| Day 60 | Career | Write-up or blog post; update resume; shortlist target roles |
| Weekend | Retro | Review the 12 weeks; plan phase 2 (role prep) in this doc |

## Parallel track: math, PyTorch, Zero to Hero

Starts Week 9 at about 3 hours a week (weekend slot), kept slow on purpose, and continues past Week 12 into the core ML phase.

| Week | Math | Zero to Hero / PyTorch |
| --- | --- | --- |
| Week 9 | 3Blue1Brown, Essence of Linear Algebra, episodes 1–5 (vectors, matrices as transformations) | — |
| Week 10 | 3Blue1Brown, Essence of Calculus (derivatives, chain rule) | Karpathy: micrograd (backprop from scratch) |
| Week 11 | Linear algebra, remaining core episodes (dot products, change of basis) | makemore part 1 (bigram model) |
| Week 12 | Probability basics: distributions, expectation, softmax, cross-entropy | PyTorch official "Learn the Basics" tutorial; makemore part 2 (MLP) |
| After Week 12 | Continue as needed | Remaining makemore parts, "Let's build GPT", the tokenizer video |

Why this order: micrograd needs derivatives and the chain rule, makemore needs matrix multiplication and softmax, and "Let's build GPT" pulls it all together.

## Progress log

Newest entries first. Claude adds a row each time you report progress.

| Date | Day(s) | What was done | Notes / carried over |
| --- | --- | --- | --- |
| Dec 16, 2026 | Day 10 (compressed) | day10/call_retry.py: a generic call_with_retry with exponential backoff, full jitter and retry_after, tested on a fake flaky API (seed 42: 9 ok, 1 bad request, which wasn't retried). | Real-call Stretch (real_call.py, max_retries=0) moved to the backlog. |
| Dec 15, 2026 | Day 9 | Validation and repair: an Incident Pydantic model (day09/models.py) and extract_retry.py, which validates each reply and, on failure, sends the bad reply plus the error list back to the model, up to 3 attempts. Each attempt is logged to attempts.jsonl | 19 texts: 7 ok on the first attempt, 12 on the second, none gave up; all 12 failures were the same invalid-JSON error at line 1 (most likely code fences), none failed a field check. Retries added 56% to the tokens (9,460 on top of 16,900) for a problem a prompt line or a fence strip would avoid. Notes in Notes.md |
| Dec 14, 2026 | Day 8 | Structured outputs: day08/extract.py pulls 6 incident fields from 19 messy messages and sorts each result into ok, truncated, not_json, bad_shape or api_error. Ran once with the format asked for only in the prompt and once with a json_schema response_format (strict) | Prompt mode 5 ok, 14 not_json (13 were valid JSON inside code fences, 1 a refusal); schema mode 17 ok, 2 api_error, because Groq checks the finished output and returns a 400 (json_validate_failed) rather than constraining tokens. Shape-valid results still had invented values: every severity was made up and identical texts got different ones; the request for DB credentials was refused in both modes. Notes in Notes.md |
| Dec 3, 2026 | Day 7 | Streaming through a server: an Express proxy (day07/server.js). POST /chat sends the prompt to Groq with stream true and passes the event stream to the client unparsed. A close listener on the response (res.writableFinished false means the client left) triggers an AbortController, and the body is piped with stream.pipeline(Readable.fromWeb(...), res). Tested with curl -N and a max time of 0.1, 0.3 and 1 s | Cutting curl off before the first byte left 0 chunks read (the AbortError comes from fetch itself); at 1 s the proxy stopped at 554 chunks, the pipeline rejected with ERR_STREAM_PREMATURE_CLOSE and the source was destroyed. In a test copy with a broken abort the proxy kept reading from 45 to 1,959 chunks after the client left. Backpressure never showed on localhost: curl --limit-rate 5k never made write() return false (peak buffer about 2 KB), because the OS socket buffers took the whole 400-540 KB answer. Bugs: controller.abort without (), no signal in the fetch, a missing return after the error reply; a port clash with another project's server was hidden because Express 5 passes the listen error to the callback. Week dates to be reset after Week 2 is finished. Open (optional): a JSON error handler, a listen error check, logging finish_reason and usage, own numbers for the no-abort case. Notes in Notes.md |
| Nov 30, 2026 | Day 6 | Streaming (SSE): captured the raw Groq stream to a file (893 events: 1 role, 127 reasoning, 764 content, 1 final), wrote a by-hand parser with httpx.stream and iter_lines, then the same with the OpenAI SDK (stream=True). Both time first event, first reasoning, first content and total, and print finish_reason and usage. 14 timed runs (10 short answers, 4 on a ~400-word prompt) plus an include_usage check | Event order is role, reasoning, content, then a last event with finish_reason and usage; reasoning and content never mix. Default effort used 72-737 reasoning tokens (26-78% of the output), reasoning_effort=low used 6-26. At low effort first event, first reasoning and first content fall within 5 ms; the first byte takes 0.37-1.02 s, partly server queue_time (0.05-0.37 s), and generation runs at about 890-980 tokens/s. Short answers: median total 0.84 s, so streaming does not shorten the total. On ~400-word answers the first text came at 0.61-1.02 s against 1.47-2.11 s for the whole answer. include_usage sends usage twice, the second time on a chunk with empty choices. Asked for 400 words, the model wrote about 650-800 and invented details (a Sambre crossing near Liège, a Redan, Jemappes); Saint-Helier for Saint Helena in 3 of 10 short runs. Finished Nov 30, after the planned Week 2 start (Nov 23); week dates not reset. Open (optional): time the handshake alone; compare effort levels changing only that setting. Notes in Notes.md |
| Nov 23, 2026 | Week 1 weekend build | Chat CLI v1 (week01-build): config.json (model, token budget, calibration numbers, prices, system prompt) loaded with clear errors; one JSONL log line per call (tokens, reasoning tokens, estimate and gap, latency, would-be cost, messages dropped, session id; failed calls are logged too); a session summary at exit; logstat.py, a report script (totals, reasoning share, p50/p95 latency, trimming); a README and a Week 1 summary page in Notes.md | 7-call test: the summary equals the sum of the log lines (1,289 input, 1,711 output of which 522 reasoning, about $0.00061 at the config prices); estimate gap 0 throughout, including three trims (2, 8 and 2 messages dropped). max_tokens=50 gave three empty length replies (reasoning used 48 of 50), all logged and kept out of the history. The model invented a new professor name each session and made up sources when asked. Prices came from a search, not Groq (its page shows none), so cost is an estimate. Open: a real 429 test, and keeping the full history apart from the trimmed copy. Notes in Notes.md |
| Nov 17, 2026 | — | Week dates reset by three weeks after a pause from Oct 30 to Nov 16 | Week 1 now runs Oct 21 – Nov 22, Week 2 starts Nov 23, and Week 12 ends Feb 7, 2027. The year-end holidays now fall in Weeks 6–7 (Dec 21 – Jan 3). The Day 1 log row still shows the earlier Oct 21 dates, as a record |
| Nov 17, 2026 | Day 5 | Multi-turn chat: CLI that keeps the message list, estimates tokens with tiktoken before each call, and trims the oldest user/assistant pairs to a token budget. Tested statelessness (with vs without history), then forgetting after a trim | Without history the same question was refused (157 prompt tokens vs 272 with it). Found a bug: the reply was appended twice, doubling history growth. The estimate was short by exactly 64 + 1 per message (hidden 64-token header, 5 tokens per message, not 4); calibrated to a gap of 0. At budget 300 one ~270-token reply pushed all older turns out (6 messages dropped), the model then could not give my name and invented an answer about dropped content. Started Oct 29, paused until Nov 16. Open: length-guard test, which file the no-history run used. Notes in Notes.md |
| Oct 28, 2026 | Day 4 | Prompting basics: CLI summarizer that fills a versioned prompt template (system and user prompt files, article in XML tags) from a file argument and a --prompt v1\|v2 option. Compared 3 temperatures on v1, then v1 vs v2 (v2 adds an exit rule, a bullets-only rule and one worked example), with 3 runs of v2 | v2 held the 4-bullet format in 9 of 9 samples (v1 broke at 1.5), but meaning errors stayed: cause and effect reversed in 2 of 3 runs at 0.7, the "article doesn't say" exit never used (0 of 9), the Finance Minister's remark misattributed or stated as fact in 8 of 9. Temperature 0 repeated the same answer every time. The example adds 353 prompt tokens per call. Reasoning is 82-91% of the output with no rise by temperature. v1 ran once per temperature, so an optional v1 rerun at 1.5 is open. Notes in Notes.md |
| Oct 26, 2026 | Day 3 | asyncio vs the Node event loop: 10 concurrent Groq calls with AsyncOpenAI, asyncio.gather and a Semaphore, timed at limits 1, 3 and 10 | Best run: 9.06 s / 2.28 s / 1.16 s (limit 1 / 3 / 10). queue_time stayed 0.05-0.54 s at every limit, so Groq did not queue the burst. An earlier run had limit 10 at 3.83 s, most likely a one-off. First run hit a 429 on tokens per minute (8,000 TPM free tier; the SDK retries twice by default). Two calls ended with finish_reason length at max_tokens 500; a one-sentence prompt fixed it. Open: the 4.0x at limit 3 may include a cold-start effect. Notes in Notes.md |
| Oct 26, 2026 | Day 2 | Python for Node devs: built logstat, a CLI that summarizes a JSONL request log (parser.py, stats.py, cli.py). Covered dicts, sets, Counter, comprehensions, f-strings, modules, argparse, try/except, exit codes and type hints | Finished after the planned Oct 22 date. Passes pyright with 0 errors. Optional [project.scripts] logstat command not set up (needs a package layout). No model call, so no finish_reason or usage to print |
| Oct 21, 2026 | Day 1 | API basics: same call via raw httpx and OpenAI SDK against Groq; ran truncation, system prompt, statelessness, and temperature experiments | Switched to Groq (no paid Claude key). Saw reasoning tokens eat a 20-token budget (empty output, finish_reason "length"); temperature 0 gave identical text but varying reasoning-token counts; queue time dominated latency. Week dates reset so Week 1 runs Oct 21 – Nov 1 and Week 12 ends Jan 17 |
| Sep 28, 2026 | — | Plan created | Starting Week 1, Day 1 |
