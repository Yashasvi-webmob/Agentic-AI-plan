# Agentic-AI-plan

A 12-week learning plan for moving into agentic AI roles: raw LLM APIs, tools, RAG, agent patterns, memory, observability, evals, then production concerns and MCP. One folder per day (`day01/`, `day02/`, …) and one per weekend build (`week01-build/`). Findings are in `Notes.md`; the plan and the reasons behind it are in `agentic-ai-learning-context.md`.

## Setup on a new machine

1. Clone the repo: `git clone git@github.com:Yashasvi-webmob/Agentic-AI-plan.git` (needs your GitHub SSH key on the new machine).
2. Install [uv](https://docs.astral.sh/uv/). Each Python day folder has its own `pyproject.toml` and `uv.lock`. Run `uv sync` inside a folder, or just `uv run <script>.py`, which creates the `.venv` on first use. `day08/` and `day09/` need Python 3.14, which uv downloads on its own.
3. Create `.env` in the repo root with one line, `GROQ_API_KEY=...`. It is git-ignored and never committed. Get the key from the Groq console if you don't have it to hand.
4. For `day07/` (Node proxy): install Node.js, then run `npm install` inside `day07/`.
5. In Claude Code, sign in with the same claude.ai account. The progress doc (linked in `CLAUDE.md`) is read and updated through the Claude Docs connector on that account, so it works the same on any machine.

`CLAUDE.md` holds the working rules, the deadline and pace check, and the current status, so Claude picks up where things stand after a fresh clone.
