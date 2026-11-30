import httpx
import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

GROQ_API_KEY = os.environ["GROQ_API_KEY"]

content_file = Path(__file__).resolve().parent / "response.txt"


def main():
    with content_file.open("w", encoding="utf-8") as out:
        with httpx.stream(
            method="POST",
            url="https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
            json={
                "model": "openai/gpt-oss-20b",
                "max_tokens": 900,
                "messages": [
                    {
                        "role": "user",
                        "content": "Hi , I am a history student. What can you tell me  about the last battle of Napoleon?",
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
            r.raise_for_status()
            for line in r.iter_lines():
                # print(repr(line))
                out.write(repr(line) + "\n")
                out.flush()


if __name__ == "__main__":
    main()
