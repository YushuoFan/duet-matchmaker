# Duet Matchmaker

**AI-powered conversational matchmaking agent for dating.**

Duet replaces the swipe-based dating paradigm with a single AI matchmaker that deeply understands each user through natural dialogue, hand-picks ONE high-quality match per cycle, coordinates mutual interest, and facilitates a real-life date.

## How It Works

```
┌────────────┐     ┌───────────────────┐     ┌──────────────────┐
│  User A    │◄───►│  Matchmaker Agent │◄───►│  User B          │
│            │     │  (Conversational  │     │                  │
│ Onboarding │     │   State Machine)  │     │ Onboarding       │
│ Profiling  │     │                   │     │ Profiling        │
│ Match Chat │     │   ┌───────────┐   │     │ Match Chat       │
│ Date Plan  │     │   │ Matching  │   │     │ Date Plan        │
│ Feedback   │     │   │ Engine    │   │     │ Feedback         │
└────────────┘     │   └───────────┘   │     └──────────────────┘
                   └───────────────────┘
```

### The User Journey

1. **Onboarding** — The AI agent has a warm, multi-turn conversation to learn who you are: your interests, values, personality, and lifestyle.
2. **Preference Discovery** — Through natural dialogue, the agent understands what you're looking for — and infers preferences you may not have stated explicitly.
3. **Match Selection** — Each cycle (e.g. weekly), the matching engine scores all eligible candidates across five dimensions and selects the single best match.
4. **Match Presentation** — The agent presents the match to each user with a personalized pitch explaining why they'd be great together.
5. **Mutual Deliberation** — Users can ask questions, raise concerns, or accept/decline. The agent handles this with honesty and grace.
6. **Date Planning** — Once both users accept, the agent suggests a venue and coordinates schedules.
7. **Post-Date Feedback** — After the date, the agent checks in and uses feedback to refine future matching.

## Architecture

```
src/duet/
├── models/          # Pydantic data models
│   ├── user.py          User, UserProfile, Gender, OnboardingStatus
│   ├── preferences.py   Preferences, DealBreaker, AgeRange
│   ├── match.py         Match, MatchStatus, MatchCycle, CompatibilityBreakdown
│   ├── conversation.py  Conversation, Message, ConversationPhase
│   └── date_plan.py     DatePlan, DateStatus, Venue
│
├── agent/           # Conversational AI matchmaker
│   ├── matchmaker.py    MatchmakerAgent — state machine with phase handlers
│   └── prompts.py       AgentPrompts — prompt templates for each phase
│
├── engine/          # Matching algorithm
│   ├── scoring.py       CompatibilityScorer — multi-dimensional scoring
│   └── matcher.py       MatchingEngine — candidate selection and cycle runner
│
├── db/              # Data layer
│   └── repository.py    InMemoryRepository (swap for SQL in production)
│
└── api/             # FastAPI REST endpoints
    ├── app.py           Application factory
    ├── deps.py          Dependency injection, LLM client
    └── routes/
        ├── users.py         User CRUD
        ├── conversations.py Chat interface
        ├── matches.py       Match cycles and results
        └── dates.py         Date planning and confirmation
```

## Compatibility Scoring

The matching engine scores candidates across five weighted dimensions:

| Dimension | Weight | What It Measures |
|-----------|--------|-----------------|
| **Interest Overlap** | 25% | Jaccard similarity of interests + alignment with desired interests |
| **Value Alignment** | 25% | Shared core values + match against desired values |
| **Personality Fit** | 20% | Shared traits + complementary pairs (e.g. introvert/extrovert) |
| **Lifestyle Compatibility** | 15% | Matching on fitness, diet, social habits, etc. |
| **Location Proximity** | 15% | Haversine distance within configured radius |

Before scoring, hard filters eliminate candidates who fail deal-breakers, gender preferences, or age range checks — in **both** directions.

## Conversation Phases

The agent operates as a state machine with these phases:

```
ONBOARDING_INTRO ──► ONBOARDING_PROFILE ──► ONBOARDING_PREFERENCES ──► IDLE
                                                                         │
    ┌────────────────────────────────────────────────────────────────────┘
    ▼
MATCH_PRESENTATION ──► MATCH_DELIBERATION ──┬──► DATE_PLANNING ──► POST_DATE_FEEDBACK
                                            │
                                            └──► IDLE (if declined)
```

Each phase has its own system prompt, transition logic, and data extraction behavior.

## Quick Start

### Install

```bash
pip install -e ".[dev]"
```

### Run Tests

```bash
pytest tests/ -v
```

### Start the API Server

```bash
uvicorn duet.api.app:create_app --factory --reload
```

### Example API Flow

**1. Create users:**

```bash
curl -X POST http://localhost:8000/api/users/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "email": "alice@example.com", "date_of_birth": "1995-06-15", "gender": "female"}'
```

**2. Start a conversation (onboarding):**

```bash
curl -X POST http://localhost:8000/api/conversations/send \
  -H "Content-Type: application/json" \
  -d '{"user_id": "<alice_id>", "message": "Hi, I just signed up!"}'
```

**3. Run a matching cycle:**

```bash
curl -X POST "http://localhost:8000/api/matches/run-cycle?cycle_number=1"
```

**4. View matches:**

```bash
curl http://localhost:8000/api/matches/user/<user_id>
```

**5. Plan a date:**

```bash
curl -X POST http://localhost:8000/api/dates/ \
  -H "Content-Type: application/json" \
  -d '{"match_id": "<match_id>"}'
```

## LLM Integration

The system uses a `LLMClient` protocol interface:

```python
class LLMClient(Protocol):
    async def chat(self, messages: list[dict[str, str]]) -> str: ...
    async def extract_json(self, prompt: str) -> dict: ...
```

A `StubLLMClient` is included for development and testing. To use a real LLM, implement the protocol with OpenAI, Anthropic, or any other provider and inject it via `deps.py`.

## Design Decisions

- **One match per cycle** — Quality over quantity. Each match gets the user's full attention.
- **Bidirectional filtering** — Hard constraints are checked in both directions; A must meet B's criteria *and* B must meet A's.
- **Decline-first signal detection** — "Not interested" won't accidentally trigger acceptance of a match.
- **Progressive profile building** — The profile is built through conversation, not forms, extracting structured data via LLM.
- **Phase-based state machine** — Clean separation of conversation contexts with appropriate prompts for each stage.
- **Pluggable LLM** — Protocol-based interface allows swapping between stub, OpenAI, or local models without changing business logic.
