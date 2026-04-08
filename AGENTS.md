# Agents

## Cursor Cloud specific instructions

### Overview

Duet Matchmaker is a single-service Python/FastAPI application — an AI-powered dating matchmaker. It uses an in-memory repository and a stub LLM client, so **no external services** (databases, caches, LLM APIs) are required for development or testing.

### Quick Reference

- **Install deps:** `pip install -e ".[dev]"`
- **Run tests:** `pytest tests/ -v`
- **Lint:** `ruff check src/ tests/`
- **Format check:** `ruff format --check src/ tests/`
- **Start dev server:** `uvicorn duet.api.app:create_app --factory --reload --host 0.0.0.0 --port 8000`

See `README.md` for the full API flow (create users, start conversations, run match cycles, plan dates).

### Caveats

- The application code lives on branch `origin/cursor/ai-matchmaking-agent-3e23`, not `main`. The `main` branch only has the initial README commit.
- `list_active_users()` in `src/duet/db/repository.py` filters on `u.is_active and u.match_cycle_active`. Users start with `match_cycle_active=False`, so the matching cycle endpoint (`POST /api/matches/run-cycle`) requires users to have completed onboarding first (which sets `match_cycle_active=True`). For quick manual testing of matching, the test fixtures in `tests/conftest.py` show how to construct ready-to-match users.
- The `StubLLMClient` in `src/duet/api/deps.py` returns canned responses. This is intentional for dev/test — no LLM API keys needed.
- `ruff check` passes cleanly; `ruff format --check` reports pre-existing formatting differences in ~10 files. This is cosmetic and does not affect functionality.
- Python 3.11+ required (`python3` on the VM, not `python`).
