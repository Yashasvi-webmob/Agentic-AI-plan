import httpx
import os
from dotenv import load_dotenv
import json
import time

load_dotenv()

GROQ_API_KEY = os.environ["GROQ_API_KEY"]


def main():
    parts = []
    finish_reason = None
    usage = None
    start = time.perf_counter()
    t_first_event = None
    t_first_reasoning = None
    t_first_content = None
    t_end = None
    with httpx.stream(
        method="POST",
        url="https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
        json={
            "model": "openai/gpt-oss-20b",
            "max_tokens": 2000,
            "reasoning_effort":"low",
            "messages": [
                {
                    "role": "user",
                    "content": "Hi , I am a history student. What can you tell me  about the last battle of Napoleon? Answer in about 400 words.",
                }
            ],
            "stream": True,
        },
        timeout=30,
    ) as r:
        if r.status_code >= 400:
            r.read()
            print(r.status_code, r.text)
            return
        for line in r.iter_lines():
            if not line.startswith("data: "):
                continue
            payload = line[len("data: ") :]
            if payload == "[DONE]":
                break
            event = json.loads(payload)
            if t_first_event is None:
                t_first_event = time.perf_counter()
            choice = event["choices"][0]
            delta = choice["delta"]
            reasoning = delta.get("reasoning")
            if reasoning and t_first_reasoning is None:
                t_first_reasoning = time.perf_counter()
            text = delta.get("content")
            if text:
                if t_first_content is None:
                    t_first_content = time.perf_counter()
                print(text, end="", flush=True)
                parts.append(text)
            if choice["finish_reason"]:
                finish_reason = choice["finish_reason"]
            if "usage" in event:
                usage = event["usage"]

        t_end = time.perf_counter()
        print()
        print("finish_reason:", finish_reason)
        print("usage:", usage)
        print("chars:", len("".join(parts)))
        for name, t in [
            ("first event", t_first_event),
            ("first reasoning", t_first_reasoning),
            ("first content", t_first_content),
            ("total", t_end),
        ]:
            print(f"{name}: {t - start:.3f}s" if t is not None else f"{name}: none")


if __name__ == "__main__":
    main()
