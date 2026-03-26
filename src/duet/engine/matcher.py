"""Matching engine — selects the single best match for a user per cycle."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Optional

from duet.engine.scoring import CompatibilityScorer
from duet.models.match import Match, MatchCycle, MatchStatus
from duet.models.preferences import Preferences
from duet.models.user import User

logger = logging.getLogger(__name__)

# Minimum score to be considered a viable match
MIN_COMPATIBILITY_THRESHOLD = 0.35


class MatchingEngine:
    """
    Selects ONE high-quality match per user per cycle.

    Strategy:
    1. Filter the candidate pool (hard constraints, deal-breakers)
    2. Score all remaining candidates
    3. Pick the single highest-scoring candidate
    4. Generate a personalized pitch for each side
    """

    def __init__(
        self,
        scorer: Optional[CompatibilityScorer] = None,
        threshold: float = MIN_COMPATIBILITY_THRESHOLD,
    ) -> None:
        self.scorer = scorer or CompatibilityScorer()
        self.threshold = threshold

    def create_cycle(self, cycle_number: int, duration_days: int = 7) -> MatchCycle:
        now = datetime.utcnow()
        return MatchCycle(
            cycle_number=cycle_number,
            started_at=now,
            ends_at=now + timedelta(days=duration_days),
        )

    def find_best_match(
        self,
        user: User,
        user_prefs: Preferences,
        candidates: list[tuple[User, Preferences]],
        previous_match_ids: Optional[set[str]] = None,
    ) -> Optional[Match]:
        """
        Find the single best match for a user from the candidate pool.

        Args:
            user: The user seeking a match.
            user_prefs: That user's preferences.
            candidates: List of (candidate_user, candidate_prefs) tuples.
            previous_match_ids: IDs of users previously matched (to avoid repeats).

        Returns:
            A Match object for the best candidate, or None if no viable match.
        """
        previous = previous_match_ids or set()
        scored: list[tuple[float, User, Preferences]] = []

        for candidate, cand_prefs in candidates:
            if candidate.id in previous:
                continue

            breakdown = self.scorer.score(user, candidate, user_prefs, cand_prefs)

            if breakdown.overall_score >= self.threshold:
                scored.append((breakdown.overall_score, candidate, cand_prefs))

        if not scored:
            logger.info("No viable matches found for user %s", user.id)
            return None

        scored.sort(key=lambda x: x[0], reverse=True)
        best_score, best_candidate, _ = scored[0]

        compatibility = self.scorer.score(user, best_candidate, user_prefs, _)

        match = Match(
            cycle_id="",
            user_a_id=user.id,
            user_b_id=best_candidate.id,
            status=MatchStatus.PENDING_A,
            compatibility=compatibility,
        )

        logger.info(
            "Best match for %s: %s (score=%.3f)",
            user.id,
            best_candidate.id,
            best_score,
        )
        return match

    def run_cycle(
        self,
        cycle: MatchCycle,
        active_users: list[tuple[User, Preferences]],
        match_history: dict[str, set[str]],
    ) -> list[Match]:
        """
        Run a full matching cycle for all active users.

        Greedy approach: iterate users in random order, assign each their
        best available match, then remove both from the pool.
        """
        available = {u.id: (u, p) for u, p in active_users}
        matches: list[Match] = []
        matched_ids: set[str] = set()

        for user_id in list(available.keys()):
            if user_id in matched_ids:
                continue

            user, user_prefs = available[user_id]
            candidates = [
                (u, p)
                for uid, (u, p) in available.items()
                if uid != user_id and uid not in matched_ids
            ]

            previous = match_history.get(user_id, set())
            match = self.find_best_match(user, user_prefs, candidates, previous)

            if match:
                match.cycle_id = cycle.id
                matches.append(match)
                matched_ids.add(match.user_a_id)
                matched_ids.add(match.user_b_id)

        logger.info(
            "Cycle %d produced %d matches from %d users",
            cycle.cycle_number,
            len(matches),
            len(active_users),
        )
        return matches
