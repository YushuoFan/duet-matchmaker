"""Tests for the compatibility scoring engine."""

from __future__ import annotations

import pytest

from duet.engine.scoring import CompatibilityScorer, ScoringWeights, _haversine
from duet.models.preferences import AgeRange, DealBreaker
from duet.models.user import Gender
from tests.conftest import make_prefs, make_user


class TestHardFilters:
    def test_same_user_rejected(self, alice, alice_prefs):
        scorer = CompatibilityScorer()
        result = scorer.score(alice, alice, alice_prefs, alice_prefs)
        assert result.overall_score == 0.0

    def test_inactive_user_rejected(self, alice, bob, alice_prefs, bob_prefs):
        bob.is_active = False
        scorer = CompatibilityScorer()
        result = scorer.score(alice, bob, alice_prefs, bob_prefs)
        assert result.overall_score == 0.0

    def test_gender_mismatch_rejected(self, alice, bob, alice_prefs, bob_prefs):
        alice_prefs.gender_preference = [Gender.FEMALE]
        scorer = CompatibilityScorer()
        result = scorer.score(alice, bob, alice_prefs, bob_prefs)
        assert result.overall_score == 0.0

    def test_age_out_of_range_rejected(self, alice, bob, alice_prefs, bob_prefs):
        alice_prefs.age_range = AgeRange(min_age=18, max_age=20)
        scorer = CompatibilityScorer()
        result = scorer.score(alice, bob, alice_prefs, bob_prefs)
        assert result.overall_score == 0.0

    def test_deal_breaker_blocks_match(self, alice, bob, alice_prefs, bob_prefs):
        alice_prefs.deal_breakers = [
            DealBreaker(category="diet", value="omnivore")
        ]
        scorer = CompatibilityScorer()
        result = scorer.score(alice, bob, alice_prefs, bob_prefs)
        assert result.overall_score == 0.0


class TestCompatibilityScoring:
    def test_high_compatibility_users(self, alice, bob, alice_prefs, bob_prefs):
        scorer = CompatibilityScorer()
        result = scorer.score(alice, bob, alice_prefs, bob_prefs)
        assert result.overall_score > 0.4
        assert len(result.highlights) > 0

    def test_low_compatibility_users(self, alice, carol, alice_prefs, carol_prefs):
        # Alice wants males, Carol is female — should be blocked by gender filter
        result = CompatibilityScorer().score(alice, carol, alice_prefs, carol_prefs)
        assert result.overall_score == 0.0

    def test_interest_overlap_calculation(self, alice, bob, alice_prefs, bob_prefs):
        scorer = CompatibilityScorer()
        result = scorer.score(alice, bob, alice_prefs, bob_prefs)
        assert result.interest_overlap > 0

    def test_value_alignment_calculation(self, alice, bob, alice_prefs, bob_prefs):
        scorer = CompatibilityScorer()
        result = scorer.score(alice, bob, alice_prefs, bob_prefs)
        assert result.value_alignment > 0

    def test_highlights_include_shared_interests(self, alice, bob, alice_prefs, bob_prefs):
        scorer = CompatibilityScorer()
        result = scorer.score(alice, bob, alice_prefs, bob_prefs)
        assert any("both love" in h.lower() or "both" in h.lower() for h in result.highlights)

    def test_proximity_same_city(self, alice, bob, alice_prefs, bob_prefs):
        scorer = CompatibilityScorer()
        result = scorer.score(alice, bob, alice_prefs, bob_prefs)
        assert result.location_proximity > 0.9

    def test_proximity_different_cities(self, alice, carol):
        alice_p = make_prefs(alice.id, gender_preference=[Gender.FEMALE])
        carol_p = make_prefs(carol.id, gender_preference=[Gender.FEMALE])
        scorer = CompatibilityScorer()
        result = scorer.score(alice, carol, alice_p, carol_p)
        assert result.location_proximity == 0.0  # >50km apart, beyond default range

    def test_custom_weights(self, alice, bob, alice_prefs, bob_prefs):
        weights = ScoringWeights(
            interests=0.5, values=0.2, personality=0.1, lifestyle=0.1, proximity=0.1
        )
        scorer = CompatibilityScorer(weights=weights)
        result = scorer.score(alice, bob, alice_prefs, bob_prefs)
        assert result.overall_score > 0

    def test_no_data_neutral_score(self):
        """Users with empty profiles get neutral (0.5) sub-scores."""
        a = make_user(name="A", email="a@x.com", gender=Gender.MALE)
        b = make_user(name="B", email="b@x.com", gender=Gender.FEMALE)
        pa = make_prefs(a.id)
        pb = make_prefs(b.id)
        scorer = CompatibilityScorer()
        result = scorer.score(a, b, pa, pb)
        assert result.overall_score == pytest.approx(0.5, abs=0.05)

    def test_compatibility_breakdown_has_reasoning(self, alice, bob, alice_prefs, bob_prefs):
        scorer = CompatibilityScorer()
        result = scorer.score(alice, bob, alice_prefs, bob_prefs)
        assert len(result.ai_reasoning) > 0
        assert "compatibility" in result.ai_reasoning.lower()


class TestHaversine:
    def test_same_point_zero_distance(self):
        assert _haversine(37.7749, -122.4194, 37.7749, -122.4194) == pytest.approx(0.0)

    def test_known_distance(self):
        # SF to NYC is ~4130 km
        dist = _haversine(37.7749, -122.4194, 40.7128, -74.0060)
        assert 4100 < dist < 4200
