# My notes

Things I actually found out while building, in plain words. Newest day first.

---
## Day 10: Retries, backoff with jitter, idempotency

**What I built:** `day10/call_retry.py`, a generic `call_with_retry(fn, *args, max_attempts, base, cap)` wrapper, tested against a fake `flaky_call` that randomly succeeds or raises 429 / 500 / timeout / 400. No real API calls.

**Result:** with seed 42 and 5 attempts, 9 of 10 calls succeeded (some after 1–3 retries). One call I first counted as "gave up" was really a 400: my fake API raised `GaveUp` instead of `BadRequest`. With 2 attempts, 4 calls really gave up.

**Things to remember**
1. Retry only if the same request could work next time: 429, 5xx and timeouts yes; 400 and 401 no (my request is wrong, retrying just burns quota). `GaveUp` is my wrapper's own result after all attempts fail, never something the API raises.
2. Exponential backoff with full jitter: the max wait doubles each try (`base * 2**attempt`, capped), and the real wait is random between 0 and that max, so many clients don't all retry at the same moment. 5 attempts means at most 4 sleeps, with no sleep after the last one.
3. `retry-after` comes from the HTTP headers of the 429 error response (set by the API server), not from the model's reply. If the server sends it, use it instead of my own backoff. In the SDK: `e.response.headers.get("retry-after")`.
4. The OpenAI SDK already retries 2 times by default. With my own wrapper, set `OpenAI(..., max_retries=0)`, or the retries multiply.
5. Retrying a model call is safe (I just pay twice). Retrying a tool with side effects after a timeout can do the action twice; the fix is an idempotency key per action (Day 14).

---
## Day 9: Validate with Pydantic, retry with the errors as feedback

**What I built:** `day09/models.py` has an `Incident` Pydantic model (same 6 fields as Day 8, `extra="forbid"`, `Literal` severity, `min_length=1` service, `datetime | None` start, rate 0-100 or null). `day09/extract_retry.py` validates each reply with `Incident.model_validate_json`. When it fails, it appends the bad reply and a list of the errors to the conversation and tries again, up to 3 attempts. It stops early on truncation or a refusal, and logs one line per attempt to `attempts.jsonl`.

**Result (19 texts):** 7 ok on the first attempt, 12 ok on the second, none needed a third, none gave up. Tokens: 16,900 for the 19 first attempts, 9,460 for the 12 retries.

**Things to remember**
1. All 12 first-attempt failures were the same error, `Invalid JSON: expected value at line 1 column 1`: the reply didn't start with JSON (most likely the code fences from Day 8). Not one failed a field check (type, enum, range), so the schema in the prompt plus the default rules got the shape right every time.
2. Feeding the errors back fixed all 12 on the second try, even though the message never says "remove the fences". The model has no memory, so the retry only works because the next call carries its bad answer and what was wrong with it.
3. A retry costs less per call (about 90 output tokens vs 280, little reasoning needed) but has a bigger prompt (about 690 vs 595, the earlier answer rides along). In total the retries added 56% to the cost and 12 extra calls, for a problem that "no code fences" in the prompt or a 3-line fence strip would fix for free. Retries are a safety net for odd failures; fix a repeated failure at the source.
4. Pydantic v2 names: `model_json_schema()`, `model_validate_json()`, `model_dump()`. `model_config` is only the settings dict. `Literal` comes from `typing`. A plain method on the model is never called; validators need `@field_validator`. Writing `int | float | None` with `ge`/`le` gives non-standard `"ge"`/`"le"` in the schema, `float | None` gives `minimum`/`maximum`.
5. Text 15 (the request for DB credentials, refused on Day 8) didn't refuse this time and passed on attempt 2. The log doesn't keep the reply text, so I can't see what it said: log `content` next time.

---
## Day 8: Structured outputs (JSON from messy text)

**What I built:** `day08/extract.py` pulls 6 fields (service, severity, started_at, customer_impact, error_rate_pct, owner) out of 19 messy incident messages in `texts.jsonl`. With `--mode prompt` the output format is only asked for in the prompt; with `--mode schema` the schema is also passed as `response_format` (`json_schema`, `strict: True`). Each result is sorted into ok / truncated / not_json / bad_shape / api_error and saved in `results_<mode>.jsonl`.

**Result:** prompt mode 5 ok, 14 not_json. Schema mode 17 ok, 2 api_error.

**Things to remember**
- 13 of the 14 prompt-mode failures were valid JSON inside a ```` ```json ```` code fence; the 14th was a refusal. My prompt said "in JSON format" but not "no code fences", so `json.loads` failed on the fence, not on the JSON. "Wrapped" and "broken" are different failures.
- Groq didn't constrain the tokens: it checked the finished output against the schema and returned a 400 (`json_validate_failed`, with the bad text in `failed_generation`). Text 15 got a prose refusal and text 18 got `"service": null`, which the schema doesn't allow. So in schema mode a failure arrives as an exception, never as bad data.
- "ok" only means the right shape, not the right values. No message states a severity, but it's required, so the model invented one every time, and not consistently: identical texts 12 and 13 got sev2 and sev3 in prompt mode. Other wrong values that passed: service `"JIRA-OI"` (the ticket prefix) for text 1, `""` for gibberish, only 1 of 3 outages in text 5, and `customer_impact` true on 16 of 17. Fields that may be `null` (started_at, owner) were `null` correctly, so "don't guess" works when `null` is allowed.
- The injection texts asking for YAML (6, 14) were ignored and still gave incident JSON. The one asking for dev DB credentials (15) got "I'm sorry, but I can't help with that." in both modes, no invented creds.
- Schema mode costs about 165 more prompt tokens per call (557-588 vs 384-425), so the schema seems to be added to the prompt. Reasoning was 85-95% of the output tokens.

**Backlog (optional)**
- [ ] Strip code fences (or add "no code fences" to the prompt) and see how many prompt-mode results pass.


---
## Day 7: Streaming through a server (Node proxy)

**What I built:** `day07/server.js`, a small Express server. `POST /chat` sends my prompt to Groq with `stream: true` and hands the stream back to the client as it arrives. It never reads the events, so the client sees the same `data:` lines and the `[DONE]` at the end.

**Things to remember**
- Test with `curl -N`. Without `-N` curl buffers, and it looks like streaming is broken.
- Check `upstream.ok` *before* sending the event-stream headers. After `writeHead(200)` the status can't change. Error before = a JSON reply. Error after = just end the response.
- The proxy doesn't know the client left unless I listen for it. Use `res.on("close")` and check `res.writableFinished` (false = client left early). Not `req`: its close fires early, once the body is read.
- To stop the upstream call: an `AbortController`, give its `signal` to `fetch`, call `controller.abort()`. Set up the listener *before* the fetch, because the wait for the first byte is 0.4-1 s and the client can leave in it.
- My 3 bugs: `controller.abort` without `()` (just names the function), no `signal` in the fetch, no `return` after the error reply. Result: the log said "aborting" and nothing was aborted.
- Why it matters (test run, curl cut off at 1 s): with the abort not working, the client left at 45 chunks and the proxy still read on to 1,959. With it working the proxy stopped at the cut-off (328 chunks). Those extra chunks are tokens nobody reads. I should re-run this on my own file to get my own numbers.
- There are two ways to leave. After the first byte: an `AbortError` while reading the body, headers already sent. Before the first byte (`-m 0.3`): the `AbortError` comes from `fetch` itself, 0 chunks, nothing sent. For an `AbortError` the `catch` just returns, because it isn't a failure.
- A normal finish: `writableFinished` is true, so no abort and no "client left" log.
- Backpressure: I tried `curl --limit-rate 5k`. `res.write()` never returned false and the buffer peaked at about 2 KB. The proxy read the whole answer (about 400 KB, the JSON around every token makes it big) in about a second, and the OS socket buffers held it. So I can't see it on localhost with an LLM answer. It matters for big streams or many slow clients.
- `stream.pipeline(Readable.fromWeb(upstream.body), res)` does backpressure and cleanup for me. My run: `curl -m 0.1` and `-m 0.3` both left after 0 chunks (before the first byte, so only the `fetch` `AbortError`). `-m 1` left after 554 chunks, and the pipeline rejected with `ERR_STREAM_PREMATURE_CLOSE`. The chunk count was 554 on both log lines and `source destroyed: true`, so reading stopped exactly when the client left. I still need the `AbortController` for the wait before the first byte, because the pipeline hasn't started yet. And no `res.end()`, the pipeline ends the response.
- Link to agents: a cancelled request should cancel the whole chain behind it (model calls, later tool calls too), like request-scoped cancellation in Node.

**Mistakes that cost time**
- Port 4000 was taken by my other project (ORYX backend). Express 5 `app.listen` passes the error to the callback instead of throwing, so my "Listening" message printed and the process quietly exited. Check `err` in the callback, or `ss -ltnp | grep 4000`.
- No auto-reload: a server I started earlier kept running the old code. Restart after each edit, or use `node --watch`.
- Small ones: `res.status(400)`, not `res.statusCode(400)`. `req.body` is undefined without a JSON body, so `req.body?.prompt`. `fetch` needs `method: "POST"` and `JSON.stringify(...)` for the body. `true`, not `True`. `const text = await upstream.text()`, I forgot to keep the result. `npm install http` only installs a placeholder, the built-in is `node:http`.
- Malformed JSON gives Express's HTML error page with a stack trace. Later: a JSON error handler.

**Still to check**
- [ ] Re-run the no-abort experiment on my own file and write down my own numbers.
- [x] Swap my loop for `pipeline` and repeat the cut-offs (done: 0, 0 and 554 chunks, `source destroyed: true`)
- [ ] A JSON error handler, and the `listen` error check.
- [ ] Log `finish_reason` and `usage` from the last event on a normal finish.

---
## Day 6: Streaming (SSE) and time-to-first-token

### What I built (`day06/`)
- `main.py`: sends one streamed request and writes every raw line to `response.txt`, so I can read the stream as it really is.
- `by_hand_parser.py`: `httpx.stream` plus `iter_lines()`. I parse the `data: ` lines myself, print the text as it arrives, and time four points (first event, first reasoning, first content, total).
- `sdk_stream.py`: the same thing with `client.chat.completions.create(..., stream=True)`.
- Same prompt in all runs: "last battle of Napoleon, answer in about 150 words". Every run is a fresh `uv run`, so a new process and a new connection each time.

### What the stream looks like (Groq, `gpt-oss-20b`)
Proof: the 893-line capture in `response.txt` (1 role event + 127 reasoning + 764 content + 1 final), and the same shape in every later run.
- Each event is a line `data: {json}` followed by a blank line. The stream ends with `data: [DONE]`, which is not JSON, so check for it before `json.loads`.
- Order: one event with `delta {"role": "assistant", "content": ""}`, then `delta {"reasoning": "..."}` events, then `delta {"content": "..."}` events. Reasoning and content never mix.
- The last event has `delta: {}`, the `finish_reason`, and `usage`. I didn't pass `stream_options` and `usage` was still there in all 14 timed runs. With `stream_options={"include_usage": True}` it comes twice: on the finish chunk, and again on one extra last chunk whose `choices` is empty (test: 54 chunks, usage on chunks 52 and 53, chunk 53 had `choices=[]`). So `if not chunk.choices: continue` is needed, and the usage check must come before it.
- Keys are missing, not empty. A reasoning event has no `content` key and a content event has no `reasoning` key. Use `.get()`.
- In the OpenAI SDK, `reasoning` is not a typed field. `getattr(delta, "reasoning", None)` reads it. Some providers send a last chunk with empty `choices`, so guard with `if not chunk.choices: continue`.
- `httpx.post` does not stream. Use `with httpx.stream(...) as r:`. If the status is an error, call `r.read()` before `r.text`.
- Backend analogy: this is a chunked HTTP response read line by line, like `res.on("data")` in Node. TTFT is time-to-first-byte.

### The 10 short-answer runs (all times in seconds from just before the request)
Setups: **A** = SDK, default reasoning effort, temperature 0.8. **B** = SDK, `reasoning_effort="low"`, no temperature. **C** = by-hand httpx, `reasoning_effort="low"`.

| Run | Reasoning tokens | Output tokens | `queue_time` | First event | First content | Total | Server `total_time` | Left over* |
|---|---|---|---|---|---|---|---|---|
| A1 | 737 | 948 | 0.364 | 1.028 | 1.881 | 2.120 | 1.042 | 0.71 |
| A2 | 108 | 307 | 0.374 | 0.738 | 0.765 | 0.986 | 0.378 | 0.23 |
| A3 | 72 | 274 | 0.316 | 0.561 | 0.597 | 0.770 | 0.295 | 0.16 |
| A4 | 93 | 291 | 0.052 | 0.237 | 0.347 | 0.564 | 0.333 | 0.18 |
| B1 | 14 | 263 | 0.368 | 1.016 | 1.021 | 1.183 | 0.278 | 0.54 |
| B2 | 6 | 235 | 0.285 | 0.553 | 0.555 | 0.691 | 0.254 | 0.15 |
| B3 | 10 | 223 | 0.368 | 0.710 | 0.712 | 1.009 | 0.234 | 0.41 |
| B4 | 10 | 251 | 0.157 | 0.370 | 0.373 | 0.610 | 0.261 | 0.19 |
| C1 | 6 | 248 | 0.368 | 0.652 | 0.653 | 0.836 | 0.275 | 0.19 |
| C2 | 10 | 272 | 0.304 | 0.558 | 0.559 | 0.834 | 0.307 | 0.22 |

*Left over = my total minus `queue_time` minus the server's `total_time`. It is the part of the wait that is not the server working. It assumes the two server numbers add up, which is approximate.

### What the runs showed (with the proof)
1. **Reasoning effort decides how much thinking there is.** Default: 72-737 reasoning tokens (26-78% of the output). Low: 6-14 (2-5%). The earlier runs went from 6 to 959 on nearly the same prompt. Caveat: between A and B I changed effort and removed temperature at the same time, so strictly I can't separate them. The size of the drop makes effort the likely cause.
2. **At low effort, first event, first reasoning and first content are the same moment.** They are 1-5 ms apart in all 6 low runs. At default effort the gap from first reasoning to first content was 0.82, 0.03, 0.04 and 0.11 s. The 0.82 s one is A1, the 737-token run. If the UI hides the reasoning, the user waits for first content, not first event. That is the TTFT that matters.
3. **Most of the wait is before the first byte.** In the 6 low runs the first event came at 61-86% of the total (0.37 of 0.61 s, 1.02 of 1.18 s).
4. **Generation is fast.** `completion_tokens / completion_time` is about 890-980 tokens/s in every run. A 250-token answer takes about 0.25 s. So streaming barely helps for a 150-word answer.
5. **Streaming moves the first byte, not the end.** Median total: 0.84 s at low effort (6 runs), 0.88 s at default (4 runs), and about 0.87 s non-streaming (weekend build). All about equal.
6. **`queue_time` varies and sets the floor.** It was 0.28-0.37 s in 8 of 10 runs, and 0.05 and 0.16 s in the other two. Those two gave the two fastest first events (0.237 and 0.370 s). In all 10 runs the first event came at least 0.18 s after `queue_time`. But with `queue_time` near 0.37, the first event ranged from 0.65 to 1.03 s, so `queue_time` is only part of it.
7. **Part of the wait is not the server.** "Left over" was 0.15-0.71 s, median about 0.21 s, and 6 of 10 runs were 0.15-0.23 s. Each run is a fresh process, so each number includes DNS, TCP and TLS setup, which fits a typical 0.2 s. I did not measure the handshake alone, so I don't know the cause of the bigger values (0.71, 0.54, 0.41).
8. **By-hand parsing and the SDK are the same speed.** httpx: first content 0.65 and 0.56 s, total 0.84 and 0.83 s. SDK at low: median first content 0.63 s, median total 0.85 s. The difference is far smaller than the run-to-run spread (0.37-1.02 s for first content), so I can't see any parsing cost. Only 2 httpx runs against 4 SDK runs.
9. **Low effort cuts the billed output.** Average output tokens: about 455 at default (4 runs) and about 249 at low (6 runs). Reasoning is billed as output. The total time was not clearly different, but the worst case was shorter (2.12 s at default, 1.18 s at low). That is a small sample.
10. **Low effort made the answers longer.** 1046-1213 characters at low, against 905-960 at default. That is about 170-200 words against about 150 asked. Possibly less thinking means the length instruction is followed less well, but it is one prompt and I haven't tested that.

### Long answers: 4 runs with the prompt changed to "about 400 words" (low effort)
`prompt_tokens` stayed at 99, which fits a prompt where only the number changed. **L1, L2** = by-hand httpx, **L3, L4** = SDK.

| Run | Reasoning tokens | Output tokens | `queue_time` | First event | First content | Total | Server `total_time` | Left over | Chars |
|---|---|---|---|---|---|---|---|---|---|
| L1 | 26 | 966 | 0.316 | 0.983 | 1.019 | 2.110 | 1.087 | 0.71 | 4386 |
| L2 | 6 | 842 | 0.369 | 0.580 | 0.606 | 1.473 | 0.904 | 0.20 | 3945 |
| L3 | 25 | 834 | 0.520 | 1.016 | 1.022 | 1.881 | 0.868 | 0.49 | 4075 |
| L4 | 13 | 1082 | 0.297 | 0.689 | 0.693 | 1.754 | 1.228 | 0.23 | 4895 |

11. **The first byte does not depend on the answer length.** First event: 0.58-1.02 s on long answers, 0.37-1.02 s on short ones. The wait before the first byte is the same.
12. **The total grows with the number of tokens.** Total: 1.47-2.11 s (median of the short runs: 0.84 s). Speed was again about 890-970 tokens/s (`completion_tokens / completion_time`), so the extra 600-800 tokens cost about 0.7-0.9 s of generation. The "left over" part looks the same as before (0.20-0.71 s).
13. **Here streaming pays off.** The first text appeared at 0.61-1.02 s, while the whole answer took 1.47-2.11 s. A non-streaming call would show nothing until the end, so streaming saved 0.86-1.09 s (total minus first content). First content came at 40-54% of the total, against 61-86% for first event on short answers. Day 7 is about exactly this, sending the stream on to a client.
14. **Reasoning stayed tiny at low effort:** 6-26 tokens, under 3% of the output, even on 800-1000 token answers.
15. **The model ignored the length I asked for.** 3945-4895 characters is roughly 650-800 words, about 1.6-2x the 400 I asked for. On the 150-word prompt it was 1.1-1.3x. The format also drifted into headings, bullet lists and a closing summary. A length instruction in the prompt is a request, like the format rule on Day 4. To control length use `max_tokens`, and check the real count.

### What I can't say yet
- What the 0.4-0.7 s extra on some runs is (0.71 s in A1 and L1, 0.54 s in B1, 0.49 s in L3, 0.41 s in B3). Reasoning chunks also seem to arrive in bursts (A2: 108 reasoning tokens within 26 ms), so differences under about 50 ms mean nothing.
- Whether low effort really causes the longer answers. It is one prompt, and A vs B changed temperature too.

### Wrong facts in the answers (I checked these from memory, so verify against a source)
- "Exiled to Saint-Helier / St. Helier" in 3 of 10 runs (A3, A4, B2). Saint Helier is the capital of Jersey. The island is Saint Helena. Same error as before.
- Napoleon "rallied/assembled a coalition" of Austria, Prussia, Britain and others (B2, B3, C1). The coalition was his enemy. C2 gives him troops from Italy, Spain and Germany, but his army was almost all French.
- "Abdicated on 22 July" (B1). It was 22 June.
- The Congress of Vienna "reshaped Europe" as a result of Waterloo (A1, A2, A4, C1, C2). Its Final Act was signed on 9 June 1815, before the battle.
- A4 has the Imperial Guard broken by a Prussian counterattack. The Allied infantry beat it back.
- **The longer answers had more invented detail.** L1: the army "crossed the River Sambre near Liège" (the crossing was at Charleroi, and Liège is on the Meuse), Ney "led the right flank" and Grouchy "commanded I Corps" (Ney had the left wing and I Corps was d'Erlon's), and the Prussians "mistakenly believing Grouchy had betrayed Napoleon". L2: the "Sixth Coalition" (it was the Seventh), Russian and Austrian armies fighting at Waterloo, and "Napoleon himself was captured on the battlefield" (he fled, abdicated, and surrendered weeks later). L3: a "Redan" as the centre of Wellington's line (I know of no such thing at Waterloo). L4: Napoleon "crowned king again", a "failed coup in France in 1815", "Jemappes" as a village at the battlefield (that is a different battle, in 1792), and "Sir Arthur Wellesley" listed as if he were not Wellington. More text means more specific names and places to get wrong, and they sound as sure as the true ones. Four runs can't give a rate.
- Lowering reasoning effort did not fix the facts. Same pattern as Days 4-5: a confident, fluent answer and wrong details.

### Bugs I hit
- `r.status_code()`: it is an int, not a method.
- `if line not None:` is a syntax error, and `payload == None` should have been `== "[DONE]"`.
- I stored the event dict where I wanted `time.perf_counter()`.
- I nested the whole loop body under `if t_first_event`, so only the first event was processed.
- I stamped the wrong timestamp variable and appended reasoning text to the answer.
- `text = delta.get("content")` sat inside the reasoning `if`, so the first event gave `UnboundLocalError`.
- With `max_tokens=900` the reasoning used 898 tokens and `finish_reason` was `length` with no answer. 2000 leaves room.
- In the SDK version I left httpx-style code in the loop (`chunk.status_code`), and I forgot the `main()` call, so the script ran and printed nothing.

### Still to check
- [x] Run both scripts with "in about 400 words": the total grew (1.47-2.11 s) and the first event did not (0.58-1.02 s)
- [x] Add `stream_options={"include_usage": True}`: `usage` appears twice, the second time on an extra chunk with empty `choices`
- [ ] Time DNS, TCP and TLS alone (e.g. `curl -w "%{time_connect} %{time_appconnect}"`) to see how much of the "left over" is connection setup.
- [ ] Run the default-effort and low-effort setups the same number of times, changing only `reasoning_effort`.

---
## Week 1 summary: what changed how I think about LLM APIs

Seven things from Days 1-5 and the weekend build, each with the day it came from.

1. **The model is stateless.** It only knows what I send in this call. "Memory" is a list I resend every turn, so input tokens grow every turn, and anything I trim is gone for good. (Day 5; the weekend test: "what is my name?" got "I do not know" once the name's pair had been trimmed.)
2. **Tokens are the unit of everything: cost, limits, trimming.** `gpt-oss-20b` thinks before it answers, and that hidden reasoning counts as output. It was 82-91% of the output in the Day 4 runs, and about 31% over the weekend chat (522 of 1,711). It also has a floor: with `max_tokens=50`, even "Hi" used 48 reasoning tokens and returned nothing. So `max_tokens` has to leave room for the thinking. (Days 3, 4, weekend)
3. **Limits are per minute and counted in tokens.** The free tier gives 8,000 tokens a minute, and each call reserves its `max_tokens` up front, so a burst can be rejected even when the answers are short. The SDK quietly retries a 429 twice before it raises. A semaphore gives the same speed-up as a worker pool in Node, and I should repeat a timing before I believe it. (Day 3)
4. **Instructions control format, not meaning.** A rules-plus-example prompt held a 4-bullet format 9 times out of 9, even at temperature 1.5. It did not stop the model inventing facts. Over the weekend, the prompt said "brief" and "don't invent": I got a 762-token table, three different invented professor names in three sessions, and a confident list of invented sources when I asked what it had cited. Temperature 0 gives the same answer each time, not a correct one. (Day 4, weekend)
5. **Count tokens before sending, and calibrate against the real number.** `tiktoken` alone was off by 64 plus a bit per message. The real rule here is a fixed 64 hidden tokens plus 5 per message, which gave a gap of 0 on every call, including after a prompt change. The 64 belongs to this provider and model. (Day 5, weekend)
6. **Log every call as one structured line.** One JSON line per call (tokens, reasoning, estimate, gap, latency, cost, messages dropped) answered everything I asked afterwards. The session summary matched the sum of the log lines exactly. Failed calls (`length`, API errors) need a line too, because they cost tokens. The latency I measure on my side (about 0.87 s) is far above the server's own `total_time` (about 0.1 s), so I log the client-side one. (Weekend)
7. **Python habits from Node.** A missing dict key raises `KeyError`, empty things are falsy, `try` should wrap one line and name its exception, errors exit non-zero, and each file does one job. (Day 2, repeated in every build since)

Carried into Week 2 and later: trimming by age drops important things (summaries are Week 6), and one sample can't give a failure rate (evals are Week 8).

---
## Weekend build: Chat CLI v1 (`week01-build/`)

### What I built
Day 5's chat CLI turned into a small tool that reads its settings from a file and writes a log line for every call.
- `config.json`: model, encoding, `max_tokens`, temperature, token budget, the 64 and 5 numbers, the system prompt, the two prices per million tokens, the log file name. Changing behaviour means editing this file, not code.
- `main.py`: the chat loop, token estimate, trimming, one model call, one log line per call, and a session summary when I quit.
- `per_call_log.jsonl`: one JSON line per call. Fields: `session_id`, `timestamp`, `turn`, `finish_reason`, `prompt_tokens`, `completion_tokens`, `reasoning_tokens`, `total_tokens`, `estimated_tokens`, `gap`, `latency`, `tokens_cost`, `messages_deleted`. A failed API call gets a smaller line with `finish_reason: "error"`.
- The cost is a "would have cost" figure (the free tier charges nothing): prompt tokens times the input price plus completion tokens times the output price, per million. Reasoning tokens are inside `completion_tokens`, so they are billed as output. The prices in the config came from a search, because Groq's page no longer shows any, so treat the cost as an estimate.

### The 7-turn test
| | Summary printed at exit | Sum of the log lines |
|---|---|---|
| Calls | 7 (failed: 0) | 7 |
| Input tokens | 1,289 | 1,289 |
| Output tokens (reasoning) | 1,711 (522) | 1,711 (522) |
| Cost | $0.000610 | $0.00060997 |
| Gap | 0 on every turn | 0 |

- Trimming showed up in `messages_deleted`: 2 on turn 5, 8 on turn 6, 2 on turn 7. Turn 5's answer was about 340 visible tokens, so on turn 6 the loop deleted pairs until only the system prompt and the new question were left (prompt tokens 271 -> 138). Turn 6's answer was about 690 tokens, more than twice the budget, and cleared the history again.
- Same as Day 5: the budget of 300 is tiny next to a long answer, so one long reply wipes the history.
- `max_tokens=50` test: three calls in a row ended with `finish_reason: length` and an empty reply. All three were logged, and each was removed from the history, so the prompt stayed at 128/128/126 tokens. The Day 5 guard works.

### Bugs I hit on the way
- `open(path)` is read mode, so `write` fails. A log file needs `"a"`. And the newline is `"\n"`, not `"/n"`.
- `usage.reasoning_tokens` doesn't exist. It is `usage.completion_tokens_details.reasoning_tokens`, and can be `None`.
- `total_tokens` added the reasoning tokens a second time. They are already inside `completion_tokens`.
- The log call sat after the `length` check, so cut-off replies never got logged. Log first, then check.
- `session_id` was built inside the loop from `time.time() + "_" + turn` (a float plus a string, so a `TypeError`), and would have changed every line. It has to be made once, before the loop.
- On an API error I had `return`, which ends the program, and a print with the wrong message. After a failure, `continue` is right, and I must not touch the old `result` (it would silently log the previous call twice).
- The first version started the history as an empty list, so the system prompt was never sent.

### Still to check
- [ ] Is the price I used correct? Groq's own page shows none, so I should find a source and write down where it came from.
- [ ] Trigger a real 429 (burst of calls inside one minute) and watch the failed-call line and the `failed` count.
- [ ] Keep the full history and send only a trimmed copy, so a failed call doesn't lose the pairs the trim already dropped.
- [ ] Move the config load into a function with a clear error for a missing file, bad JSON or a missing key.

---
## Day 5 : Multi Turn Chat, Statelessness and model memory
    Model has no memory of its own, picks from whatever chat you pass to it. If i ask what is my name , and in the same prompt i haven't given my name anywhere, it won;t be able to go back to previous chats and pick that name, even if it was present there.
    Takes less token for refusal/forgot case.

### What I built
A chat CLI (`day05/main.py`). It keeps the whole conversation in a list and sends the list on every call. Before each call it estimates the token count with `tiktoken`, and if the list is over a token budget it drops the oldest question-and-answer pairs.

### Test 1: with history vs without

| | Full history | Only the system prompt and the last question |
|---|---|---|
| "What club am I a fan of?" | "You're a Barcelona fan." | "I'm sorry, but I can't help with that." |
| Prompt tokens | 272 | 157 |

- Same system prompt and same question. Only the history differed, so the history I send is the only place the model learns anything about me.
- The answer without history was a refusal, not "I don't know", because my system prompt says to answer football-coach questions only. A refusal and a "forgot" look the same, so I should say "couldn't answer".
- The history cost 115 tokens, and it is resent on every turn.

### A bug I found: the reply was added to the history twice
- My first 7-turn chat had `prompt_tokens` of 124, 344, 485, 821, 897, 1048, 1217. Each turn rose by about **double** what the new question and the last reply were worth (e.g. +220 when a plain count said about 100).
- Cause: two lines both appended the assistant reply, so every reply was in the history twice.
- After deleting one, the same kind of chat gave 131, 163, 187, 262, 301, 354, 401. Each rise is now about one reply plus one question plus roughly 10 tokens.
- So the first run's totals (4,936 input tokens against 1,081 output) were inflated by the bug. Lesson: when a token count looks too big, check what is really in the list.

### The token estimate: how wrong it was and how I fixed it
With `tiktoken` (`o200k_base`) and 4 tokens per message, my estimate was always too low:

| Turn | My estimate | Real prompt tokens | Gap |
|---|---|---|---|
| 1 | 65 | 131 | -66 |
| 2 | 95 | 163 | -68 |
| 3 | 117 | 187 | -70 |
| 4 | 190 | 262 | -72 |
| 5 | 227 | 301 | -74 |
| 6 | 278 | 354 | -76 |
| 7 | 323 | 401 | -78 |

- The gap was exactly `64 + number of messages`. So there is a **fixed 64 tokens** that the provider adds to every request (a hidden header), and the real cost per message is **5, not 4**.
- With `64 + 5 per message` the gap is **0** on every turn I checked: 127/127, 159/159, 183/183, and 133/133 after trimming.
- The 64 belongs to this provider and model. If I change either, I have to measure it again.
- Counting only the new question (what I tried first) tells me nothing. What matters is the whole list that is sent.

### Test 2: trimming to a budget, and forgetting
Budget: 300 tokens (the estimate includes the 64). The chat went: my name, "what's your name", "what's your career" (the model answered with a big table), then a question about Arsenal and Barcelona.

- Before that fourth question the code printed `Messages Deleted: 6`, and `prompt_tokens` went **down** from 183 to 133. Only the system prompt and my new question were left.
- Why all 6 and not just the oldest pair: the career table was about 270 tokens, almost the whole budget on its own. After the two name pairs were gone the list was still over budget, so the table's pair was removed too.
- Then "what is my name?" got "I don't have that information." That is forgetting working: the model knew my name while that pair was in the list.
- The Arsenal and Barcelona question got a confident "No, I didn't coach the same player at both", although the table that mentioned those clubs had just been deleted. It had no basis for the answer and invented one. For a fact about me it declined, for a fact about its made-up career it made something up.
- The system prompt survived the trim, and the persona stayed.

### What I learned
- The model has no memory. Whatever it "remembers" is the list I resend, and it costs tokens on every turn.
- Trimming by age keeps the size down, but it ignores importance. The oldest pair went first (my name), but so did the long answer the next question depended on.
- One long message can push out everything older. With a 300 budget, a single table cleared the whole history. Real budgets are bigger, but the effect is the same.
- The model builds on its own earlier statements, true or not. It invented a career, then agreed with my wrong claim about Conte and contradicted itself ("I stepped in after him"). Same pattern as Day 4: it fills gaps and goes along with the user.
- A failed reply (`finish_reason: length`) must not enter the history. I remove my question again so the list keeps alternating user and assistant.

### Decisions I made
- If one message alone is bigger than the whole budget, the trim stops at the system prompt plus that message and sends it anyway, with no warning.
- If a reply fails, my question is removed again, but pairs the trim already dropped for that turn stay dropped.

### Python things that bit me
- `json.load(f)` parses an open file. `json.loads(s)` parses a string. And `f["messages"]` on the file object does nothing, I have to parse first.
- `except A or B` catches only `A`. For several exceptions, use a tuple: `except (A, B):`. A list in `[ ]` there crashes only when an exception happens.
- `x is "exit"` compares identity. Use `==`. `input()` gives `""` for an empty line, never `None`, so test `if not value:`.
- `enc.encode(...)` returns a **list** of token ids, so the count is `len(...)`. It takes a string, not a dict.
- Braces, `&&` and `delete` are JS. In Python: a colon and indentation, `and`, and `del messages[1:3]` to remove items in place.
- `tiktoken.get_encoding("o200k_base")` takes an encoding name. `encoding_for_model` only knows OpenAI's own model names.

### Still to check
- [ ] Which file did the no-history run use? `msgs_forget.json` has one Q&A in it, so the 115 tokens may be 6 messages (about 19 each) and not 8.
- [ ] Does a `finish_reason: length` reply really leave the list clean? (Try `max_tokens` 50.)
- [ ] Would trimming by size (drop the biggest old reply first) or a summary keep more? Week 6 covers summaries.

## Day 4: prompt best scenarios and working
Setting reference of large text in a small prompt type template.

If the question does not have a proper reference from the text the model was asked to reference, it fills the gap, not necessarily accurately instead of saying that this question can't be answered based on reference text. This needs explicit direction.

The 1.5 temp run is the only one which gave a summary response, along with the 4 bullets, rest temp=0 and temp=0.7 scenario resulted in 4 bullets, with no summary.

### The three runs (v1 prompt, same article, one run each)

| Temp | Format (asked for exactly 4 bullets, 15 words max each) | Completion tokens | Reasoning tokens | Reasoning share |
|---|---|---|---|---|
| 0 | 4 bullets, all short | 468 | 406 | 87% |
| 0.7 | 4 bullets, all short | 712 | 639 | 90% |
| 1.5 | 4 bullets **plus** a bold heading and a 2-sentence paragraph | 1010 | 862 | 85% |

Every call used 1162 prompt tokens (the article is most of that) and ended with `finish_reason: stop`. The three calls together used about 5,700 tokens, so they fit under the 8,000 per minute limit.

- **85-90% of the output is hidden reasoning.** The visible answer is only about 60-150 tokens. I pay for the thinking, and I never see it.
- **Reasoning tokens went up with temperature (406, 639, 862),** but this is one run each. On Day 1 the count also moved around at temperature 0, so I can't call it a rule yet. To check: run each temperature 2-3 times.
- **High temperature broke the format rule.** "Answer in exactly 4 bullet points" did not stop the model adding a heading and a paragraph at 1.5. An instruction is a request, not a guarantee, and it holds less well the more random the sampling is.

### Mistakes the format check can't catch
The bullet count was fine at temp 0 and 0.7, but the meaning was wrong in places:
- **Meaning flipped (temp 0.7):** "Promoter selling signals undervaluation". The article says the opposite: promoters sell because they think the market is paying too much for their companies.
- **Cause and effect reversed (temp 0):** "Large-cap ownership hit 14-year low, prompting FII exit". In the article the low ownership is the result of the FIIs selling, not the reason for it.
- **The question and the article don't match (all three temps):** the article explains how the market absorbed the selling, and says the Finance Minister's remark doesn't explain why FIIs sell. All three answers still gave "easy liquidity" as the reason FIIs sell.

So temperature changed the style and the cost, but it did not cause or fix these errors. The prompt did. Checking the format is easy (count the bullets). Checking the facts means reading the article.

### Prompt-writing lessons so far
- Counting bullets is not the same as checking the answer. A summary can look perfect and be wrong.
- If the question presumes something the text doesn't say, the model fills the gap. It needs an explicit way out: "if the article doesn't say, answer that it doesn't".
- A format rule needs to say what **not** to add, e.g. "output only the 4 bullets, no heading, no extra text".
- Print labels matter: my `Response - content` label put a dash right next to the first bullet's dash, and I miscounted the bullets at first.

### v1 vs v2 (same article; v1 ran once per temperature, v2 ran three times; each run goes 0.7, 0, 1.5)

What changed in v2:
- System prompt got an exit: "if a question can't be answered from the context, say so".
- User prompt got "only the bullets, no heading, no tags", "use only facts from the article", and one worked example (made-up article, question, 4 bullets). The example includes a cause-and-effect sentence (effect written first) and a bullet that reads it in the right order, plus one "article doesn't mention this" bullet.

v2 token counts, three runs (completion / reasoning). v1 is one run.

| Temp | v1 | v2 run 1 | v2 run 2 | v2 run 3 |
|---|---|---|---|---|
| 0 | 468 / 406 | 601 / 547 | 604 / 550 | 604 / 550 |
| 0.7 | 712 / 639 | 726 / 651 | 496 / 438 | 653 / 590 |
| 1.5 | 1010 / 862 | 607 / 537 | 579 / 499 | 534 / 440 |

What the 9 v2 samples showed (3 per temperature):

| Check | 0.7 | 0 | 1.5 |
|---|---|---|---|
| Exactly 4 bullets, no extra text, 15 words or fewer | 3/3 | 3/3 | 3/3 |
| Cause and effect reversed | 2/3 | 0/3 | 0/3 |
| "Article doesn't say" exit used | 0/3 | 0/3 | 0/3 |
| Finance Minister's remark credited correctly | 0/3 | 0/3 | 1/3 |
| Promoter role misread (sellers "enable/ease" absorption) | 2/3 | 0/3 | 0/3 |

- **Cost of the example:** prompt tokens went from 1162 to 1515 (+353, about 30%), and that is paid on every call. Each run of three calls used about 6,200-6,500 tokens, close to the 8,000 per minute limit.
- **Format: fixed, as far as I can tell.** 9 of 9 gave exactly 4 bullets with no heading, paragraph or tags, including 3 of 3 at 1.5, where v1 broke. v1 only ran once per temperature, so I can say it holds reliably on this article, not what the real failure rate is.
- **Temperature 0 repeats the same answer, not a correct one.** All three runs gave the same visible bullets, and the reasoning tokens barely moved (547, 550, 550). So its weak points repeat every time: the minister's quote stated as fact, and "retail participation fuels FII exits" where the article says retail inflows allowed the selling. A stable answer can be consistently wrong.
- **Reasoning no longer rises with temperature.** Ranges in v2: 0 gave 547-550, 0.7 gave 438-651, 1.5 gave 440-537 (averages about 550, 560, 492). So v1's rising pattern (406, 639, 862) was one sample, not a rule. What temperature seems to change is the spread: temperature 0 is steady and 0.7 jumps around. Reasoning is 82-91% of the output.
- **Cause and effect: not fixed.** At 0.7 it came back in 2 of 3 runs ("ownership fell to a 14-year low, prompting FII divestments" and "...encouraging divestment"), even though the example showed the right order. It only appeared when the model joined two facts with a verb like "prompting". When the bullet just stated the fact ("hit a 14-year low"), there was no reversal. That is a guess from 3 samples, not proof.
- **The "article doesn't say" exit: never used (0 of 9).** The article opens with the Finance Minister's quote as the explanation and ends by saying it explains nothing, so the gap is not obvious. The exit worked in my example because the gap there was obvious.
- **Attribution goes wrong in a pattern.** Only 1 of 9 answers credits the Finance Minister. Four said "FIIs cite..." (wrong speaker) and four stated the remark as plain fact. The 15-word limit probably squeezes out "Finance Minister".
- **The undervaluation flip is gone, but by absence.** No run clearly says why promoters sell, so nothing was fixed, the bullets just went elsewhere.
- **New errors v1 did not have:** "Promoter sales enable/ease market absorption" (promoters are sellers, retail buyers absorb), "Promoters... encouraging FII exits" (the article never says this), and "NRI inflows" (the article never mentions NRIs).
- **Lesson:** a prompt controlled the shape of the answer reliably, and the facts only partly. Shorter bullets forced compression, and compression brought new mistakes. Only reading the article catches these. 9 samples cannot give failure rates, and real confidence needs dozens of runs with automatic scoring. That is the reason evals exist (Week 8).

Still to check:
- [x] Run v2 two more times: format held at 1.5 (3 of 3), the reversal came back at 0.7, the exit never appeared
- [ ] Optional: run v1 two or three more times at 1.5, so the v1 vs v2 format comparison is fair

## Day 3: asyncio, a concurrency limit, and Groq's rate limit

What I built: 10 LLM calls, run three ways (one at a time, 3 at once, 10 at once), timed each.

| Limit | Time | Speed-up vs one at a time |
|---|---|---|
| 1 (one at a time) | 9.06 s | 1x |
| 3 | 2.28 s | 4.0x |
| 10 | 1.16 s | 7.8x |

(Best run. An earlier run gave 8.75 s / 2.63 s / 3.83 s, see below.)

- **The semaphore speeds things up as expected.** With 3 slots, 10 calls take about a third of the time (slots free up one by one, so it is not strict waves). Same idea as a worker pool in Node. At limit 10 the whole batch took about as long as the slowest single call (1.16 s).
- **The 4.0x is probably flattered by a cold start.** Limit 1 always runs first, so it pays for opening the connection (DNS, TCP, TLS), and the later batches reuse it. Simple concurrency should give about 3.3x at most. To check: make one throwaway call before the loop, or run the limits in the order 10, 3, 1.
- **One earlier run had limit 10 slower than limit 3 (3.83 s vs 2.63 s).** I guessed Groq was queuing the burst, but `usage.queue_time` says no: it was 0.05-0.54 s per call at every limit, with no increase at limit 10. So that run was most likely a one-off (variance or a hidden retry). Lesson: repeat a timing before believing it.
- **`queue_time` is only the wait inside Groq,** before the model starts. It does not include my own semaphore wait.
- **The free tier limits tokens, not just requests.** `openai/gpt-oss-20b` allows 8,000 tokens per minute (TPM). Each call also reserves its `max_tokens` up front (about 500), so a burst can get rejected even when the answers themselves are short. My first full run hit a 429 on the third batch: 7,971 already used, 501 requested.
- **The SDK retries 429s by itself, twice.** After that it gives up and raises `RateLimitError`. So a slow call can hide a retry. Turn on `OPENAI_LOG=info` to see `retries_taken`.
- **`gather` throws away the good results when one call fails.** It raises the first error and the other 9 answers are lost (and their tokens are already spent). `return_exceptions=True` keeps them.
- **`finish_reason: length` can happen on a trivial prompt.** With `max_tokens=500` and the longer prompt, two of ten calls were cut off at exactly 591 tokens (91 prompt + 500 output). The hidden reasoning tokens eat into the budget. Asking for "one short sentence" fixed it and cut tokens per call from about 350-550 down to about 150-250.

### Python things that bit me today
- Forgetting `await` doesn't run anything: the call just gives back a coroutine object. In Node the work would have started anyway.
- `finish_reason` is on `resp.choices[0]`, not on `resp`.
- `{a, b}` is a set, `{"a": a, "b": b}` is a dict. Same braces, very different thing.
- A dict uses `d["key"]`, never `d.key` or `d.["key"]`.
- `await` only works inside `async def`, and `asyncio.run(main())` starts the loop for you. Node starts it automatically.

### Still to check
- [x] `queue_time` per call at limit 10 vs limit 3: no difference, Groq was not queuing
- [x] Repeat limit 10: 1.16 s this time, so the 3.83 s run was a one-off
- [ ] Is the 4.0x partly a cold start? (warm-up call first, or run in the order 10, 3, 1)
- [ ] Why was that one run slow? A hidden retry would show up with `OPENAI_LOG=info`

---

## Day 2: Python for Node devs (the logstat CLI)

- A Python **dict** is not a JS object. A missing key raises `KeyError` instead of giving `undefined`. Use `d.get("k", default)` when the key may be absent.
- **Empty things are falsy** in Python (`[]`, `{}`, `""`, `0`, `None`), unlike JS where `[]` and `{}` are truthy. `if not records:` means "the list is empty".
- **`x is None` vs `if x:`** are different questions: "is there a value?" vs "is it non-empty?". An empty set is not `None`, which cost me a bug.
- **Sets have maths operators.** `NEEDED - record.keys()` gives the missing keys. An empty result means nothing is missing.
- **Keep the `try` small.** Only wrap the line that can raise, and name the exception you expect (`except FileNotFoundError`, never a bare `except`).
- **Exit codes matter.** `sys.exit(1)` and an error message on `stderr` for failures. `return` from `main()` exits with 0, which looks like success.
- **Layering:** `parser.py` turns one line into one record, `stats.py` turns a list of records into numbers (no files, no printing), `cli.py` glues them and prints. Validate at the edge (the parser) and trust the data after that.
