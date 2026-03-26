# AI Matchmaking Agent Product Spec

## 1) Product Vision

Build a conversational AI matchmaker that helps users:

1. express what they want in a partner through dialogue, not forms,
2. receive one high-quality match per cycle (default: weekly),
3. confirm mutual intent with minimal messaging friction, and
4. get to a real-world date with logistics finalized.

This product is intentionally **not swipe-based**. It optimizes for quality, trust, and offline outcomes over in-app engagement loops.

---

## 2) Product Principles

1. **Low effort, high confidence:** user should not need to browse profiles endlessly.
2. **One meaningful introduction at a time:** scarcity drives focus and better decision quality.
3. **Conversation-first understanding:** preferences and constraints are learned iteratively.
4. **Mutual respect and consent at every step:** no pressure, no ambiguity.
5. **Outcome over activity:** success is measured by quality dates and user satisfaction, not swipe counts.

---

## 3) Target User Jobs-to-be-Done

### Primary jobs
- "Understand what I actually want, even if I struggle to articulate it."
- "Do the filtering for me and only bring me someone genuinely promising."
- "Handle awkward coordination and get us to a concrete date plan quickly."

### Secondary jobs
- "Protect my time from low-intent or unsafe interactions."
- "Give me clear reasons why this match is a fit."
- "Learn from my feedback so recommendations improve each cycle."

---

## 4) End-to-End User Experience

## Phase A: Onboarding & Preference Discovery

The agent starts a guided but natural conversation to establish:
- relationship intent (long-term, short-term, exploratory),
- values and lifestyle compatibility,
- practical constraints (distance, schedule, deal-breakers),
- communication style,
- date preferences and boundaries.

### UX pattern
- 5-10 minute chat, split into short conversational modules.
- Agent asks clarifying follow-ups only when uncertainty is high.
- Agent reflects back an editable "Match Brief" summary for confirmation.

### Output artifact
`User Match Brief` with confidence scores per attribute:
- Hard constraints (must-have / must-not)
- Soft preferences (nice-to-have)
- Personality and values vectors
- Date logistics preferences

## Phase B: Weekly Match Cycle (One Match)

Once per cycle:
1. Agent searches ranked candidate pool.
2. Agent selects one best candidate.
3. Agent generates a short rationale ("Why this match") for both parties.
4. Agent asks each user privately for opt-in.

Only if both users opt in does the introduction proceed.

## Phase C: AI-Facilitated Introduction

Agent opens a shared thread with:
- concise introductions,
- compatibility highlights,
- suggested first topic starters (optional).

The agent moderates for tone, keeps momentum, and can "nudge" if thread stalls.

## Phase D: Date Finalization

If intent is positive, the agent shifts to logistics:
- propose 2-3 date options aligned to both preferences and schedules,
- mediate time/place selection,
- confirm final plan with both users.

### Output artifact
`Date Plan Card`:
- date/time,
- venue or activity,
- meeting details,
- optional safety reminders.

## Phase E: Post-Date Feedback Loop

Within 24-48 hours, each user gets a private check-in:
- Did you meet?
- How was the quality of fit?
- Would you like another date with this person?
- What should I adjust in future matching?

Feedback updates user embeddings, preference graph weights, and future ranking.

---

## 5) Conversation Design

## Agent persona
- Warm, concise, non-judgmental, direct.
- Prioritizes clarity over over-chatting.
- Avoids therapy framing; stays in matchmaking assistant role.

## Dialogue framework
- **Discover:** gather explicit and implicit preference signals.
- **Confirm:** summarize and ask for correction.
- **Recommend:** present one match with reasons.
- **Coordinate:** reduce logistical friction to secure a date.
- **Learn:** capture feedback and update model state.

## Example onboarding prompts
- "Tell me about someone you felt deeply compatible with. What made that work?"
- "What are three non-negotiables for you?"
- "What relationship pace feels right for you right now?"
- "What would make a first date feel easy and comfortable?"

---

## 6) Matching System Architecture

## 6.1 Data Model (high level)

For each user:
- Demographics and eligibility metadata
- Hard filters (age range, radius, intent, etc.)
- Preference graph (weighted attributes)
- Values/personality embedding
- Behavioral signals (responsiveness, follow-through, civility)
- Safety/trust score bands
- Date readiness score

For each pair:
- Compatibility score decomposition
- Risk flags / policy constraints
- Mutual intent probability
- Date conversion probability

## 6.2 Candidate Retrieval

Two-stage ranking:

1. **Eligibility + hard filters**
   - legal/safety constraints, geographic and orientation fit, availability filters.
2. **Quality ranking**
   - weighted blend of:
     - explicit preference fit,
     - inferred compatibility embedding similarity,
     - reciprocal preference fit,
     - reliability/intent indicators,
     - novelty/diversity constraints.

## 6.3 One-Match Selection Policy

At cycle time, select highest expected-value candidate under constraints:

`EV = P(mutual_opt_in) * P(date_happens) * P(date_quality>=threshold)`

Subject to:
- fairness quotas / exposure balancing,
- cooldown windows (avoid repeat resurfacing too soon),
- user state constraints (pause, travel, inactive),
- safety gating.

## 6.4 Mutual Intent Orchestration

Before revealing full details:
- ask both users a private, lightweight yes/no/maybe.
- if one declines, do not expose identity to the other side.
- if both accept, open shared channel.

## 6.5 Date Planning Engine

Inputs:
- preference constraints (budget, vibe, food/activity, distance),
- schedule windows,
- local venue candidates.

Output:
- 2-3 best options with reasoned fit and fallback.
- Final confirmed plan with reminders.

---

## 7) AI Components

1. **Preference Extraction Model**
   - maps free-form chat to structured preference graph + uncertainty estimates.
2. **Compatibility Scoring Service**
   - combines embeddings, explicit rules, and reciprocal fit modeling.
3. **Conversation Orchestrator**
   - state machine + LLM prompts for each phase.
4. **Date Planner**
   - constraint solver for schedule + venue recommendations.
5. **Feedback Learner**
   - online updates from opt-in, date outcomes, and satisfaction surveys.
6. **Safety/Policy Classifier**
   - detects harassment, coercion, scams, hate speech, age-risk signals.

---

## 8) Trust, Safety, and Consent

Non-negotiable controls:
- age verification and legal eligibility gates,
- block/report system with immediate enforcement paths,
- proactive abuse/toxicity detection in messages,
- consent checkpoints before each phase transition,
- identity/privacy controls (share minimal personal info by default),
- safety tips before first in-person meeting.

Escalation:
- high-risk conversations route to human moderation queue.
- repeat offenders down-ranked, restricted, or removed.

---

## 9) Metrics and North Star

## North Star
`High-Quality Date Rate (HQDR)`:
percentage of match cycles that lead to an in-person date both users rate above quality threshold.

## Primary funnel metrics
1. Onboarding completion rate
2. Weekly recommendation acceptance rate (per side)
3. Mutual opt-in rate
4. Date plan confirmation rate
5. Date occurrence verification rate
6. Post-date positive satisfaction rate
7. 30-day retention tied to successful matches

## Guardrail metrics
- safety incident rate per 1k conversations
- false positive moderation rate
- response latency percentile
- fairness parity across demographic cohorts

---

## 10) Product Requirements (MVP -> V1)

## MVP scope
- Conversational onboarding + editable Match Brief
- Weekly single recommendation
- Double opt-in before introduction
- Basic introduction thread with AI nudges
- Date coordination for time/place selection
- Post-date feedback capture
- Core safety features (block/report + basic toxicity filtering)

## V1 enhancements
- richer personality/value modeling
- dynamic cycle frequency (based on readiness)
- better venue intelligence and reservations integrations
- explanation transparency controls ("why this match")
- adaptive communication coaching for both users

---

## 11) State Machine (Product Logic)

Each user profile has states:

1. `DISCOVERY_PENDING`
2. `READY_FOR_CYCLE`
3. `MATCH_PROPOSED`
4. `AWAITING_PRIVATE_DECISION`
5. `INTRO_ACTIVE`
6. `DATE_COORDINATION`
7. `DATE_CONFIRMED`
8. `POST_DATE_FEEDBACK`
9. `PAUSED`

Transitions require explicit conditions (e.g., mutual consent, safety pass, scheduling completion).

---

## 12) Sample Weekly Cycle Timeline

- Day 0: user is in READY_FOR_CYCLE
- Day 1: agent computes top candidate, sends private recommendation
- Day 1-2: collect both private decisions
- Day 2: if mutual yes, open intro thread
- Day 2-4: agent nudges toward date intent
- Day 4-6: agent proposes options and confirms date plan
- Day 7+: post-date check-in and model update

---

## 13) Technical Delivery Blueprint

## Backend services
- `profile-service`: user profile + match brief storage
- `matching-service`: retrieval/ranking + one-match selection
- `conversation-service`: chat orchestration and state transitions
- `coordination-service`: scheduling + date plan generation
- `safety-service`: moderation and risk scoring
- `analytics-service`: event logging and KPI dashboards

## Data stores
- OLTP database for user and state data
- vector DB for embeddings
- feature store for ranking features
- event stream for behavioral telemetry

## APIs (illustrative)
- `POST /onboarding/message`
- `GET /cycle/recommendation`
- `POST /cycle/decision`
- `POST /intro/message`
- `POST /date/plan/propose`
- `POST /date/plan/confirm`
- `POST /feedback/post-date`

---

## 14) Risks and Mitigations

1. **Cold start quality**
   - Mitigation: richer onboarding dialogue + conservative confidence thresholds.
2. **Over-optimization to short-term conversion**
   - Mitigation: optimize for post-date quality, not only acceptance.
3. **Safety failure modes**
   - Mitigation: strict policy gating, human escalation, incident retrospectives.
4. **User over-reliance on AI decisions**
   - Mitigation: transparent match rationale and user override controls.
5. **Bias and fairness drift**
   - Mitigation: cohort-level audits, parity constraints, periodic model recalibration.

---

## 15) Launch Plan (Phased)

1. **Internal alpha**
   - test conversation quality, state machine stability, safety pipelines.
2. **City-limited beta**
   - validate match acceptance and date conversion in constrained geography.
3. **General rollout**
   - scale ranking infra, expand date planning coverage, continue safety hardening.

---

## 16) What "Minimal User Effort" Means (Operationally)

The product should allow a user to:
- spend less than 10 minutes per cycle on active interaction,
- make at most 2-3 explicit decisions per cycle (accept/decline, choose date option),
- avoid long back-and-forth scheduling messages,
- still retain full consent and control at each critical step.

This keeps effort low without sacrificing autonomy, transparency, or safety.
