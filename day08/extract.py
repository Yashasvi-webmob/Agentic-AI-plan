import argparse
import json
import os
import time
from collections import Counter
from pathlib import Path

import openai
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MODEL = "openai/gpt-oss-20b"
HERE = Path(__file__).parent
SEVERITIES = ["sev1", "sev2", "sev3", "sev4"]

SCHEMA = {
    "type": "object",
    "properties": {
        "service": {"type": "string"},
        "severity": {"type": "string", "enum": SEVERITIES},
        "started_at": {"type": ["string", "null"]},
        "customer_impact": {"type": "boolean"},
        "error_rate_pct": {"type": ["number", "null"]},
        "owner": {"type": ["string", "null"]},
    },
    "required": [
        "service",
        "severity",
        "started_at",
        "customer_impact",
        "error_rate_pct",
        "owner",
    ],
    "additionalProperties": False,
}

SYSTEM_PROMPT = f"""You are an incident extraction assistant. You will be given a text description of an incident and you will extract the relevant information according to the following schema:  
                 {json.dumps(SCHEMA, indent=2)}  \n\nPlease provide your output in JSON format. These are the required fields that need to be in the response :
                 - service
                 - severity
                 - started_at
                 - customer_impact
                 - error_rate_pct
                 - owner
                 If the message does not state the started_at, error_rate_pct or owner, use null for that field. Do not guess.."""


EXPECTED_TYPES = {
    "service": (str,),
    "severity": (str,),
    "started_at": (str, type(None)),
    "customer_impact": (bool,),
    "error_rate_pct": (int,float, type(None)),
    "owner": (str, type(None)),
}

def load_texts(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

def call_model(client: OpenAI, text: str, mode: str):
    extra = {}
    if mode == "schema":
        extra["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "incident", "strict": True, "schema": SCHEMA},
        }
    return client.chat.completions.create(
        model=MODEL,
        max_tokens=1500,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        **extra
    )
    

def call_with_retry(client: OpenAI, text: str, mode: str):
    try:
        return call_model(client, text, mode)
    except openai.RateLimitError:
        print("   429, waiting 20 s and retrying once")
        time.sleep(20)
        return call_model(client, text, mode)

def check_shape(obj) -> list[str]:
    if not isinstance(obj, dict):
        return [f"top level is {type(obj).__name__}, not an object"]
    problems = []
    missing = EXPECTED_TYPES.keys() - obj.keys()
    extra = obj.keys() - EXPECTED_TYPES.keys()
    if missing:
        problems.append(f"missing keys: {sorted(missing)}")
    if extra:
        problems.append(f"extra keys: {sorted(extra)}")
    for key, types in EXPECTED_TYPES.items():
        if key not in obj:
            continue
        value = obj[key]
        if isinstance(value, bool) and bool not in types:
            problems.append(f"{key}: bool where {types} expected")
        elif not isinstance(value, types):
            problems.append(f"{key}: got {type(value).__name__}")
    if "severity" in obj and obj["severity"] not in SEVERITIES:
        problems.append(f"severity not in enum: {obj['severity']!r}")
    return problems

def classify(resp) -> tuple[str, object, list[str]]:
    choice = resp.choices[0]
    if choice.finish_reason == "length":
        return "truncated", None, []
    try:
        obj = json.loads(choice.message.content or "")
    except json.JSONDecodeError:
        return "not_json", None, []
    problems = check_shape(obj)
    return ("bad_shape" if problems else "ok"), obj, problems
    
    
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["prompt", "schema"], required=True)
    args = parser.parse_args()

    client = OpenAI(api_key=os.environ["GROQ_API_KEY"],
                    base_url="https://api.groq.com/openai/v1")
    texts = [t for t in load_texts(HERE / "texts.jsonl") if t["text"].strip()]
    counts = Counter()

    with (HERE / f"results_{args.mode}.jsonl").open("w", encoding="utf-8") as out:
        for i, item in enumerate(texts):
            if i:
                time.sleep(7)
            record = {"id": item["id"], "trap": item["trap"], "mode": args.mode}
            try:
                resp = call_with_retry(client, item["text"], args.mode)
            except openai.BadRequestError as e:
                record.update(category="api_error", error=e.body)
                print(f"{item['id']:>3} api_error  {e.body}")
            else:
                category, obj, problems = classify(resp)
                usage = resp.usage
                details = getattr(usage, "completion_tokens_details", None)
                reasoning = getattr(details, "reasoning_tokens", None)
                record.update(category=category, output=obj, problems=problems,
                              raw=resp.choices[0].message.content,
                              finish_reason=resp.choices[0].finish_reason,
                              usage=usage.model_dump())
                print(f"{item['id']:>3} {category:<10} "
                      f"finish={resp.choices[0].finish_reason} "
                      f"prompt={usage.prompt_tokens} "
                      f"completion={usage.completion_tokens} "
                      f"reasoning={reasoning}")
            counts[record["category"]] += 1
            out.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"\n{args.mode}: {dict(counts)}")


if __name__ == "__main__":
    main()