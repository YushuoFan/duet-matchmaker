# AI Matchmaking Agent Product Spec

## 1. Product vision

Build an AI-powered matchmaking agent inside a dating app that helps users reach a high-quality real-life date with as little effort as possible.

The agent does not ask users to swipe through a large catalog of people. Instead, it acts like a thoughtful personal matchmaker:

1. learns who the user is through ongoing dialogue
2. identifies one highly promising match per cycle
3. verifies reciprocal interest with both parties
4. coordinates a date plan and drives it to completion

The product should feel less like browsing and more like having a trusted concierge for dating.

## 2. Product principles

### 2.1 Minimize user effort

Users should not need to write long bios, manage many chats, or coordinate logistics manually. The system should carry most of the operational burden.

### 2.2 Favor quality over volume

A single high-conviction introduction is more valuable than endless low-signal options. The core promise is one strong match, not unlimited browsing.

### 2.3 Earn trust through transparency

The agent must clearly explain why a match is being recommended, what information was used, and what actions it will take next.

### 2.4 Design for real-world outcomes

The success metric is not message count or time spent in-app. The north star is high-quality first dates that users are excited to attend.

### 2.5 Protect emotional safety

Dating is high-stakes and personal. The system must avoid manipulation, pressure, false certainty, and unsafe in-person situations.

## 3. Target user

### Primary segment

Busy professionals who want a serious or genuinely intentional dating experience, are fatigued by swipe apps, and would prefer a curated match over managing dozens of low-quality conversations.

### Secondary segment

Users who are open to dating but struggle with:

- articulating preferences in a profile
- filtering large numbers of weak matches
- starting conversations
- planning dates

## 4. User jobs to be done

Users hire this product to:

- understand what kind of partner they are actually compatible with
- reduce the time and cognitive load of dating
- avoid repetitive early-stage chat with poor-fit matches
- feel confident that the recommended person is serious and screened
- get to an in-person date without awkward coordination overhead

## 5. Core product loop

The core loop runs on a cadence such as weekly, though cadence can later become adaptive based on supply quality and user preferences.

### Step 1: Intake and preference discovery

The agent starts with a conversational onboarding flow rather than a static form. It learns:

- relationship intent
- values and lifestyle
- attraction patterns
- non-negotiables
- communication style
- schedule and geography constraints
- ideal date style
- dealbreakers and safety boundaries

The conversation should be progressive. The agent does not need to ask everything up front. It can build a durable preference model over time.

### Step 2: Candidate generation

The system identifies a pool of candidate matches using hard constraints first, then compatibility ranking:

- age, location, relationship goals
- availability and date feasibility
- safety and trust thresholds
- value alignment
- communication compatibility
- inferred attraction likelihood

### Step 3: Match selection

The system recommends exactly one match per cycle when confidence is sufficiently high. If no high-quality match exists, the product should skip the cycle rather than show a weak recommendation.

### Step 4: Mutual interest coordination

The agent privately validates interest from both users before revealing the match. It can do this via structured prompts, lightweight summaries, or staged disclosures.

### Step 5: Intro and context transfer

Once both sides express interest, the agent reveals the match and provides:

- why the match was selected
- a short personality and compatibility summary
- suggested conversation hooks
- confidence-building context that reduces awkwardness

### Step 6: Date planning

The agent actively coordinates a real-life date:

- proposes time windows
- suggests venues aligned with both users' preferences and neighborhood constraints
- resolves scheduling conflicts
- confirms logistics
- sends reminders and follow-ups

### Step 7: Feedback and model learning

After the intro and again after the date, the agent gathers structured and unstructured feedback to improve future recommendations.

## 6. Experience design

## 6.1 Onboarding experience

The onboarding should feel like a warm, intelligent conversation with a matchmaker.

Example topics:

- "What kind of relationship are you hoping to build?"
- "Tell me about the last person you felt genuinely excited about."
- "What usually makes you lose interest early?"
- "What does a great first date feel like to you?"
- "What parts of dating do you want me to handle for you?"

The product should summarize back what it has learned in plain language and let the user edit it:

- "You seem to value emotional maturity, curiosity, and follow-through."
- "You prefer direct communication and low-key but thoughtful first dates."
- "You are open to different backgrounds, but not to partners who are unclear about commitment."

This reflection builds trust and improves model accuracy.

## 6.2 Weekly matchmaking cycle

Each cycle should have a clear state:

- learning
- searching
- evaluating
- awaiting mutual interest confirmation
- intro ready
- date being arranged
- completed
- skipped due to low-confidence supply

The user should always know where the process stands without being overwhelmed.

## 6.3 Match reveal

The reveal should feel curated and deliberate, not like a random profile card.

Recommended reveal elements:

- one-sentence reason this match stands out
- 3 to 5 compatibility reasons
- any practical fit indicators, such as distance or compatible schedules
- a concise humanized profile
- an explicit statement that mutual interest has already been established

## 6.4 Date concierge

This is the product's strongest wedge versus traditional dating apps.

The agent should:

- collect time preferences from each user
- recommend 2 to 3 concrete plans
- offer easy accept / tweak / decline actions
- confirm the final plan in a single message thread
- handle reminders and rescheduling

The ideal user experience is: "I said yes to the person, and the app took care of the rest."

## 7. Agent system design

The product can be thought of as five cooperating AI capabilities.

### 7.1 Preference understanding agent

Responsibilities:

- extract structured preferences from free-form conversation
- infer latent preferences carefully
- maintain a living user preference graph
- detect uncertainty and ask targeted follow-up questions

Outputs:

- explicit preferences
- inferred preferences with confidence scores
- non-negotiables
- safety or trust sensitivities
- date format preferences

### 7.2 Match ranking agent

Responsibilities:

- score candidate compatibility
- balance hard filters and softer dimensions
- maximize expected date quality, not mere reply probability
- ensure diversity and avoid overfitting to narrow heuristics

Outputs:

- ranked candidate list
- rationale summary
- confidence score
- explanation trace for internal auditing

### 7.3 Mutual interest agent

Responsibilities:

- present each user with a lightweight teaser or rationale
- gather consent and intent before intro
- avoid emotional over-investment before mutuality is confirmed

Outputs:

- yes / no / maybe signals
- confidence in interest
- preferred intro style

### 7.4 Date coordination agent

Responsibilities:

- collect scheduling constraints
- propose feasible venues and times
- manage confirmation and reminders
- gracefully recover from declines or schedule drift

Outputs:

- proposed date options
- confirmed itinerary
- fallback plan if needed

### 7.5 Feedback learning agent

Responsibilities:

- collect post-match and post-date feedback
- distinguish chemistry issues from filter-quality issues
- update the user model without overreacting to one data point

Outputs:

- updated preference embeddings and rules
- outcome labels
- experimentation signals for ranking improvement

## 8. Data model

Each user should have a structured profile that is continuously updated from conversation and behavior.

Suggested entities:

- identity and verification status
- relationship intent
- demographic preferences
- values and lifestyle traits
- attraction indicators
- communication style
- logistics constraints
- safety preferences
- date preferences
- historical outcomes

Important distinction:

- explicit stated preference
- inferred preference
- system assumption awaiting confirmation

This separation prevents the agent from sounding overly certain about things the user never actually said.

## 9. Matching logic

The matching system should optimize for "high-quality probable date" rather than "highest theoretical compatibility."

### Required filters

- location feasibility
- age range
- relationship-goal alignment
- major dealbreakers
- account trust / verification threshold
- recent responsiveness / availability

### Ranking dimensions

- values alignment
- lifestyle compatibility
- conversational chemistry potential
- attraction likelihood
- date feasibility within the next 7 to 10 days
- seriousness and follow-through probability

### Recommendation policy

- recommend one match only if confidence clears a threshold
- if confidence is below threshold, skip the cycle and explain why
- preserve user trust by avoiding filler matches

## 10. Conversation design principles

### The agent should sound

- warm
- concise
- thoughtful
- confident but never presumptuous
- proactive in logistics

### The agent should avoid

- therapy-like overreach
- fake intimacy
- manipulative urgency
- making unsupported claims such as "this is your perfect match"
- excessive verbosity

### Example interaction style

Bad:
"We found your soulmate. You two are destined to connect."

Better:
"I found one person who looks unusually promising for you this week. You both care about ambition, emotional steadiness, and planning real dates instead of endless texting."

## 11. Trust, safety, and policy guardrails

This area is mission-critical.

### Identity and authenticity

- verified identity or progressive trust tiers
- fraud and catfish detection
- suspicious behavior review

### In-person safety

- default first-date recommendations should be public venues
- easy pre-date safety checklist
- optional friend-share or check-in features
- strong abuse reporting and rapid intervention

### Consent and privacy

- never reveal a user's private details without consent
- staged profile exposure before mutual interest
- explain what information the AI is using and storing
- give users control to correct or delete inferred preferences

### Emotional safety

- avoid coercive nudges
- avoid guilt-inducing copy if a user declines a match
- avoid exposing users to repeated rejection loops with visible counts

## 12. Failure states and recovery

### No good match this cycle

Tell the user plainly that the system did not find a high-conviction fit and continue learning rather than lowering the bar.

### One-sided interest

Do not create visible rejection events. Simply continue the process and refine future selection.

### Scheduling failure

Offer a quick fallback: alternate time, alternate venue, or requeue the match if interest remains high.

### Low confidence in user preferences

Ask one or two targeted questions instead of making broad low-quality recommendations.

## 13. Metrics

## 13.1 North-star metric

High-quality first dates per active user.

This can be operationalized as:

- confirmed first dates scheduled
- attendance rate
- post-date satisfaction from both users

## 13.2 Leading metrics

- onboarding completion rate
- preference-model confidence score
- percentage of cycles with a high-confidence match
- mutual-interest conversion rate
- intro-to-date conversion rate
- scheduling completion rate
- median user effort per successful date

## 13.3 Quality metrics

- user-rated match quality
- user-rated explanation quality
- repeat usage after date outcome
- skip-cycle acceptance without churn

## 13.4 Safety metrics

- report rate
- no-show rate
- suspicious-account detection precision
- block / harassment incidence

## 14. MVP scope

The MVP should prove that concierge-style matchmaking creates better outcomes than browsing.

### Include in MVP

- conversational onboarding
- structured preference memory
- one match per weekly cycle
- mutual-interest confirmation
- AI-assisted date coordination
- post-date feedback capture
- basic identity verification and reporting tools

### Exclude from MVP

- unlimited browsing
- group events
- long-term relationship coaching
- fully autonomous off-platform messaging
- highly complex multi-match queueing

## 15. Candidate MVP flow

1. User joins and completes a 10 to 15 minute onboarding conversation.
2. Agent summarizes preferences and asks for approval.
3. During the next cycle, the system evaluates candidate pool quality.
4. If a strong match exists, the agent asks each side privately if they want an intro.
5. If both say yes, the agent reveals the match with a concise rationale.
6. The agent proposes 2 to 3 first-date plans based on both schedules and neighborhoods.
7. Users confirm or tweak a plan.
8. After the date window, the agent asks both sides for lightweight feedback.

## 16. Differentiation

Compared with swipe apps, this product differentiates on:

- lower cognitive load
- fewer but better introductions
- mutual interest before reveal
- real-world date completion as the core outcome
- AI as a trusted operator, not just a chatbot wrapper

Compared with human matchmaking, it differentiates on:

- much lower cost
- higher frequency of learning loops
- scalable logistics coordination
- personalized yet always-available conversational support

## 17. Key risks

### Supply risk

If the pool quality is weak, the one-match promise can backfire. The product should explicitly support skipped cycles to preserve trust.

### Cold-start risk

The system may not know enough about users initially. Strong onboarding and progressive learning are essential.

### Over-automation risk

Users may feel the product is making intimate decisions for them. The system must keep consent checkpoints and editable preference summaries.

### Explanation risk

If the rationale sounds generic or wrong, trust drops quickly. Explanations must be grounded in actual user signals.

## 18. Experimentation roadmap

### Experiment set A: onboarding quality

- short vs long conversational onboarding
- reflective summaries after every few questions vs only at the end
- text-only vs voice-assisted intake

### Experiment set B: reveal design

- rationale-first reveal vs profile-first reveal
- stronger mutual-interest framing vs softer framing

### Experiment set C: date coordination

- one recommended plan vs three plan options
- agent-led venue suggestion vs users choose neighborhood first

### Experiment set D: match cadence

- weekly default vs adaptive cadence based on supply and responsiveness

## 19. Open questions

- Should users ever be allowed to browse backup matches, or should the product remain strictly one-at-a-time?
- How much of the mutual-interest step should be visible to users?
- Should date planning happen entirely in-app, or can it bridge to calendar and reservation systems?
- How should the system recover if one user is enthusiastic but chronically unavailable?
- What verification level is required before a user can be recommended?

## 20. One-sentence positioning

"A personal AI matchmaker that learns your type, finds one great match at a time, and gets you all the way to a real date."
