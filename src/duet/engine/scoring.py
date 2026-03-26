"""Compatibility scoring between two users."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from duet.models.match import CompatibilityBreakdown
from duet.models.preferences import Preferences
from duet.models.user import User


@dataclass
class ScoringWeights:
    """Configurable weights for each compatibility dimension."""

    interests: float = 0.25
    values: float = 0.25
    personality: float = 0.20
    lifestyle: float = 0.15
    proximity: float = 0.15


class CompatibilityScorer:
    """Scores compatibility between two users based on multiple dimensions."""

    def __init__(self, weights: Optional[ScoringWeights] = None) -> None:
        self.weights = weights or ScoringWeights()

    def score(
        self,
        user_a: User,
        user_b: User,
        prefs_a: Preferences,
        prefs_b: Preferences,
    ) -> CompatibilityBreakdown:
        if not self._passes_hard_filters(user_a, user_b, prefs_a, prefs_b):
            return CompatibilityBreakdown(overall_score=0.0)

        interest_score = self._interest_overlap(user_a, user_b, prefs_a, prefs_b)
        value_score = self._value_alignment(user_a, user_b, prefs_a, prefs_b)
        personality_score = self._personality_compatibility(user_a, user_b, prefs_a, prefs_b)
        lifestyle_score = self._lifestyle_compatibility(user_a, user_b)
        proximity_score = self._location_proximity(user_a, user_b, prefs_a, prefs_b)

        w = self.weights
        overall = (
            w.interests * interest_score
            + w.values * value_score
            + w.personality * personality_score
            + w.lifestyle * lifestyle_score
            + w.proximity * proximity_score
        )

        highlights = self._generate_highlights(user_a, user_b, prefs_a, prefs_b)

        return CompatibilityBreakdown(
            overall_score=round(overall, 3),
            interest_overlap=round(interest_score, 3),
            value_alignment=round(value_score, 3),
            personality_compatibility=round(personality_score, 3),
            lifestyle_compatibility=round(lifestyle_score, 3),
            location_proximity=round(proximity_score, 3),
            highlights=highlights,
            ai_reasoning=self._build_reasoning(
                user_a, user_b, overall, highlights
            ),
        )

    def _passes_hard_filters(
        self,
        user_a: User,
        user_b: User,
        prefs_a: Preferences,
        prefs_b: Preferences,
    ) -> bool:
        """Check deal-breakers and hard constraints for BOTH directions."""
        if user_a.id == user_b.id:
            return False

        if not user_a.is_active or not user_b.is_active:
            return False

        # Gender preference check (bidirectional)
        if prefs_a.gender_preference and user_b.gender not in prefs_a.gender_preference:
            return False
        if prefs_b.gender_preference and user_a.gender not in prefs_b.gender_preference:
            return False

        # Age range check (bidirectional)
        if not (prefs_a.age_range.min_age <= user_b.age <= prefs_a.age_range.max_age):
            return False
        if not (prefs_b.age_range.min_age <= user_a.age <= prefs_b.age_range.max_age):
            return False

        # Deal-breaker check
        if self._has_deal_breaker_conflict(user_a, user_b, prefs_a):
            return False
        if self._has_deal_breaker_conflict(user_b, user_a, prefs_b):
            return False

        return True

    def _has_deal_breaker_conflict(
        self, seeker: User, candidate: User, seeker_prefs: Preferences
    ) -> bool:
        candidate_traits = set()
        candidate_traits.update(candidate.profile.interests)
        candidate_traits.update(candidate.profile.values)
        for k, v in candidate.profile.lifestyle.items():
            candidate_traits.add(f"{k}:{v}")
            candidate_traits.add(v)

        for db in seeker_prefs.deal_breakers:
            if db.value.lower() in {t.lower() for t in candidate_traits}:
                return True
        return False

    def _interest_overlap(
        self,
        user_a: User,
        user_b: User,
        prefs_a: Preferences,
        prefs_b: Preferences,
    ) -> float:
        a_interests = set(i.lower() for i in user_a.profile.interests)
        b_interests = set(i.lower() for i in user_b.profile.interests)

        if not a_interests and not b_interests:
            return 0.5  # neutral when no data

        # Direct overlap
        if a_interests and b_interests:
            overlap = len(a_interests & b_interests)
            union = len(a_interests | b_interests)
            jaccard = overlap / union if union > 0 else 0
        else:
            jaccard = 0

        # Match against desired interests
        desired_a = set(i.lower() for i in prefs_a.desired_interests)
        desired_b = set(i.lower() for i in prefs_b.desired_interests)

        desired_match_a = (
            len(desired_a & b_interests) / len(desired_a) if desired_a else 0.5
        )
        desired_match_b = (
            len(desired_b & a_interests) / len(desired_b) if desired_b else 0.5
        )

        return 0.4 * jaccard + 0.3 * desired_match_a + 0.3 * desired_match_b

    def _value_alignment(
        self,
        user_a: User,
        user_b: User,
        prefs_a: Preferences,
        prefs_b: Preferences,
    ) -> float:
        a_values = set(v.lower() for v in user_a.profile.values)
        b_values = set(v.lower() for v in user_b.profile.values)

        if not a_values and not b_values:
            return 0.5

        overlap = len(a_values & b_values)
        union = len(a_values | b_values)
        jaccard = overlap / union if union > 0 else 0

        desired_a = set(v.lower() for v in prefs_a.desired_values)
        desired_b = set(v.lower() for v in prefs_b.desired_values)

        desired_match = 0.5
        if desired_a and b_values:
            desired_match = len(desired_a & b_values) / len(desired_a)
        if desired_b and a_values:
            other = len(desired_b & a_values) / len(desired_b)
            desired_match = (desired_match + other) / 2

        return 0.5 * jaccard + 0.5 * desired_match

    def _personality_compatibility(
        self,
        user_a: User,
        user_b: User,
        prefs_a: Preferences,
        prefs_b: Preferences,
    ) -> float:
        a_traits = set(t.lower() for t in user_a.profile.personality_traits)
        b_traits = set(t.lower() for t in user_b.profile.personality_traits)

        if not a_traits and not b_traits:
            return 0.5

        # Some traits work well when shared, others when complementary
        complementary_pairs = {
            ("introverted", "extroverted"),
            ("spontaneous", "organized"),
            ("analytical", "creative"),
            ("adventurous", "homebody"),
        }

        shared_score = 0.0
        complement_score = 0.0

        if a_traits and b_traits:
            overlap = a_traits & b_traits
            shared_score = len(overlap) / max(len(a_traits), len(b_traits))

            for t_a, t_b in complementary_pairs:
                if (t_a in a_traits and t_b in b_traits) or (
                    t_b in a_traits and t_a in b_traits
                ):
                    complement_score += 0.25

        complement_score = min(complement_score, 1.0)

        desired_a = set(t.lower() for t in prefs_a.desired_personality)
        desired_match = 0.5
        if desired_a and b_traits:
            desired_match = len(desired_a & b_traits) / len(desired_a)

        return 0.35 * shared_score + 0.30 * complement_score + 0.35 * desired_match

    def _lifestyle_compatibility(self, user_a: User, user_b: User) -> float:
        a_life = user_a.profile.lifestyle
        b_life = user_b.profile.lifestyle

        if not a_life and not b_life:
            return 0.5

        all_keys = set(a_life.keys()) | set(b_life.keys())
        if not all_keys:
            return 0.5

        matches = sum(
            1
            for k in all_keys
            if k in a_life and k in b_life and a_life[k].lower() == b_life[k].lower()
        )
        shared_keys = sum(1 for k in all_keys if k in a_life and k in b_life)

        return matches / shared_keys if shared_keys > 0 else 0.5

    def _location_proximity(
        self,
        user_a: User,
        user_b: User,
        prefs_a: Preferences,
        prefs_b: Preferences,
    ) -> float:
        lat_a, lng_a = user_a.profile.location_lat, user_a.profile.location_lng
        lat_b, lng_b = user_b.profile.location_lat, user_b.profile.location_lng

        if lat_a is None or lng_a is None or lat_b is None or lng_b is None:
            if user_a.profile.location_city and user_b.profile.location_city:
                return (
                    1.0
                    if user_a.profile.location_city.lower()
                    == user_b.profile.location_city.lower()
                    else 0.3
                )
            return 0.5

        distance_km = _haversine(lat_a, lng_a, lat_b, lng_b)
        max_dist = min(prefs_a.distance_range.max_km, prefs_b.distance_range.max_km)

        if distance_km > max_dist:
            return 0.0
        return max(0.0, 1.0 - (distance_km / max_dist))

    def _generate_highlights(
        self,
        user_a: User,
        user_b: User,
        prefs_a: Preferences,
        prefs_b: Preferences,
    ) -> list[str]:
        highlights = []
        shared_interests = set(i.lower() for i in user_a.profile.interests) & set(
            i.lower() for i in user_b.profile.interests
        )
        if shared_interests:
            items = ", ".join(sorted(shared_interests)[:3])
            highlights.append(f"You both love {items}")

        shared_values = set(v.lower() for v in user_a.profile.values) & set(
            v.lower() for v in user_b.profile.values
        )
        if shared_values:
            items = ", ".join(sorted(shared_values)[:3])
            highlights.append(f"Shared values: {items}")

        if (
            user_a.profile.location_city
            and user_b.profile.location_city
            and user_a.profile.location_city.lower() == user_b.profile.location_city.lower()
        ):
            highlights.append(f"Both in {user_a.profile.location_city}")

        return highlights

    def _build_reasoning(
        self,
        user_a: User,
        user_b: User,
        overall: float,
        highlights: list[str],
    ) -> str:
        quality = "excellent" if overall >= 0.75 else "good" if overall >= 0.5 else "moderate"
        highlight_text = "; ".join(highlights) if highlights else "potential for connection"
        return (
            f"This is a {quality} match ({overall:.0%} compatibility). "
            f"Key factors: {highlight_text}."
        )


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in km between two lat/lng points."""
    earth_radius_km = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return earth_radius_km * c
