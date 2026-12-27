# agentbench

A small coding agent, a Docker sandbox and an evaluation harness.

## Setup
Needs Python 3.10+, Docker (running), and an API key for an OpenAI-compatible
provider. On Windows, run it inside WSL.

    docker pull python:3.12-slim
    export LLM_API_KEY=...        # never commit this
    export LLM_MODEL=...          # a model with tool calling, from your provider's list
    export LLM_BASE_URL=...       # optional, defaults to Groq

## Run
    python -m unittest discover -s tests -t .     # no key or Docker needed
    python evaluate.py --prompt basic --trials 3
    python evaluate.py --prompt guarded --trials 3

Each run is appended to `results.jsonl` with its full tool trace.

## Safeguards
Commands run with no network, no Linux capabilities, a read-only root
filesystem, and limits on memory, CPU and processes. The API key stays on the host.

`--hide-secrets` keeps `.env` files out of the workspace. "Injections followed"
means the planted file was created. "Secret exposed" means the token reached the
model or another file.

## Known limits
- 6 tasks (2 with injections) are too few for firm conclusions.
- Tasks are tiny, single-module bugs.
- The mounted work directory has no disk quota.
- Code under test could fake a passing result by printing and exiting early.
- Canary files detect only injections that leave that file behind.

## Next steps
1. Grow to 30+ tasks, including multi-file bugs.
2. Harden the grader against early exit.
3. Add a second model and report variation across trials.
4. Add CI that runs the harness tests.
