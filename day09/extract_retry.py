from openai import OpenAI
from models import Incident
import json
import os
from dotenv import load_dotenv
import time
from pydantic import ValidationError
from collections import Counter
import sys

load_dotenv()  # Load environment variables from .env file

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

MODEL = "openai/gpt-oss-20b"
SYSTEM_PROMPT = f"""You are an incident extraction assistant. 
You will be given a text description of an incident and you will extract the relevant information according to the following schema:
{json.dumps(Incident.model_json_schema(), indent=2)}  
\n\nPlease provide your output in JSON format. 
These are the required fields that need to be in the response :
- service
- severity
- started_at
- customer_impact
- error_rate_pct
- owner
 If the message does not state started_at, error_rate_pct or owner, use null for that field. Do not guess these.
The other fields are always required:

service: the component the message names. If none is named, use "unknown".
severity: if not stated, use "sev3" for a slowdown or partial failure and "sev2" for something fully down.
customer_impact: true only if the message says users or customers are affected; otherwise false."""


def call_model(client, msgs: list):
    return client.chat.completions.create(
        model=MODEL,
        max_tokens=1500,
        messages=msgs,
    )


def build_messages(texts: dict) -> list[dict]:
    system = {"role": "system", "content": SYSTEM_PROMPT}
    messages = [system]
    messages.append({"role": "user", "content": texts})
    return messages


def feedback(errors) -> str:
    lines = [f"- {'.'.join(map(str, e['loc'])) or 'json'}: {e['msg']}" for e in errors]
    return (
        "Your JSON failed validation:\n"
        + "\n".join(lines)
        + "\nReturn only the corrected JSON object."
    )


def log_attempt(out, entry, attempt, outcome, usage, errors=None):
    out.write(
        json.dumps(
            {
                "id": entry["id"],
                "attempt": attempt,
                "outcome": outcome,
                "tokens": usage.total_tokens,
                "errors": errors,
            },
            default=str,
        )
        + "\n"
    )


def main():
    limit = (
        int(sys.argv[1]) if len(sys.argv) > 1 else None
    )  # e.g. `uv run extract_retry.py 3`

    # 1. read the inputs (this file is only read, then closed)
    with open("texts.jsonl", encoding="utf-8") as f:
        texts = [json.loads(line) for line in f if line.strip()]
    texts = [t for t in texts if t["text"].strip()][:limit]

    client = OpenAI(api_key=GROQ_API_KEY, base_url="https://api.groq.com/openai/v1")
    counts = Counter()  # one final outcome per text
    first_tokens = retry_tokens = 0  # cost of attempt 1 vs attempts 2-3

    # 2. the log file is the one we write to
    with open("attempts.jsonl", "w", encoding="utf-8") as out:
        for entry in texts:
            messages = build_messages(entry["text"])  # fresh conversation per text

            for attempt in range(1, 4):
                time.sleep(7)  # stay under 8k tokens/min
                response = call_model(client, messages)
                finish_reason = response.choices[0].finish_reason
                usage = response.usage
                content = response.choices[0].message.content or ""
                print(
                    f"{entry['id']:>3} try {attempt} finish={finish_reason} "
                    f"prompt={usage.prompt_tokens} completion={usage.completion_tokens}"
                )

                if attempt == 1:
                    first_tokens += usage.total_tokens
                else:
                    retry_tokens += usage.total_tokens

                # decide this attempt's outcome
                if finish_reason == "length":
                    outcome = "truncated"  # retry can't fix: needs more max_tokens
                elif "{" not in content:
                    outcome = "refused"  # retry can't fix: it will refuse again
                else:
                    try:
                        Incident.model_validate_json(content)
                        outcome = f"ok_on_{attempt}"
                    except ValidationError as e:
                        errors = e.errors(include_url=False)
                        print(f"    invalid: {feedback(errors)}")
                        log_attempt(out, entry, attempt, "invalid", usage, errors)
                        # give the model its bad answer + what was wrong, then try again
                        messages.append({"role": "assistant", "content": content})
                        messages.append({"role": "user", "content": feedback(errors)})
                        continue

                log_attempt(out, entry, attempt, outcome, usage)
                counts[outcome] += 1
                break  # final outcome: next text
            else:
                counts["gave_up"] += 1  # 3 invalid attempts in a row

    # 3. summary
    print(f"\noutcomes ({len(texts)} texts): {dict(counts)}")
    print(f"tokens: first attempts {first_tokens}, retries {retry_tokens}")


if __name__ == "__main__":
    main()
