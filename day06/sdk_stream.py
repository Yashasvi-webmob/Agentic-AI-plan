import os
from dotenv import load_dotenv
import time
from openai import OpenAI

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

    client = OpenAI(
        api_key=GROQ_API_KEY,
        base_url="https://api.groq.com/openai/v1",
    )
    stream = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        max_tokens=2000,
        # temperature=0.8,
        reasoning_effort="low",
        messages=[
            {
                "role": "user",
                "content": "Hi , I am a history student. What can you tell me  about the last battle of Napoleon? Answer in about 400 words.",
            }
        ],
        stream=True,
    )

    # Each iteration gives one parsed event as an object. The SDK already did the
    # line splitting, the "data: " stripping, the [DONE] check and json.loads for you.
    for chunk in stream:
        # Stamp the first-event time once, before any other check.
        if t_first_event is None:
            t_first_event = time.perf_counter()

        # Keep the usage block if this chunk has it. On Groq it arrives on the last
        # chunk. Do this before the choices check, because some providers send usage
        # on a chunk whose choices list is empty.
        if chunk.usage:
            usage = chunk.usage

        # Skip chunks with no choices, so chunk.choices[0] can't raise IndexError.
        if not chunk.choices:
            continue

        # The first (and only) choice, and its delta: the new piece of text in this chunk.
        choice = chunk.choices[0]
        delta = choice.delta

        # The reasoning text is not a typed field in the SDK, so read it with getattr.
        # It is None on chunks that carry no reasoning.
        reasoning = getattr(delta, "reasoning", None)
        if reasoning and t_first_reasoning is None:
            t_first_reasoning = time.perf_counter()  # first reasoning token, stamped once

        # The visible answer text. It is None or "" on reasoning chunks and the final chunk.
        text = delta.content
        if text:
            if t_first_content is None:
                t_first_content = time.perf_counter()  # first answer token, stamped once
            print(text, end="", flush=True)  # show it as it arrives, no newline
            parts.append(text)  # keep it, so you can count characters at the end

        # finish_reason is None on every chunk except the last one.
        if choice.finish_reason:
            finish_reason = choice.finish_reason

    # The loop ended, so the stream is finished. De-indent from here:
    # this block runs once, not once per chunk.
    t_end = time.perf_counter()
    print()  # move to a new line after the streamed answer
    print("finish_reason:", finish_reason)
    print("usage:", usage)
    print("chars:", len("".join(parts)))
    for name, t in [
        ("first event", t_first_event),
        ("first reasoning", t_first_reasoning),
        ("first content", t_first_content),
        ("total", t_end),
    ]:
        # Print each time as seconds since the request started. Show "none" if it never happened.
        print(f"{name}: {t - start:.3f}s" if t is not None else f"{name}: none")


if __name__ == "__main__":
    main()