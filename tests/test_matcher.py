"""Tests for the matching engine."""

from __future__ import annotations

from datetime import date

from duet.engine.matcher import MatchingEngine
from duet.models.match import MatchStatus
from duet.models.user import Gender
from tests.conftest import make_prefs, make_user


class TestFindBestMatch:
    def test_finds_best_match(self, alice, bob, carol, alice_prefs, bob_prefs, carol_prefs):
        engine = MatchingEngine()
        candidates = [(bob, bob_prefs), (carol, carol_prefs)]
        match = engine.find_best_match(alice, alice_prefs, candidates)
        # Alice wants males and Bob is male, Carol is female
        assert match is not None
        assert match.user_b_id == bob.id

    def test_no_match_when_empty_pool(self, alice, alice_prefs):
        engine = MatchingEngine()
        match = engine.find_best_match(alice, alice_prefs, [])
        assert match is None

    def test_no_match_when_all_filtered(self, alice, alice_prefs, carol, carol_prefs):
        engine = MatchingEngine()
        # Alice wants males, Carol is female
        match = engine.find_best_match(alice, alice_prefs, [(carol, carol_prefs)])
        assert match is None

    def test_excludes_previous_matches(self, alice, bob, alice_prefs, bob_prefs):
        engine = MatchingEngine()
        match = engine.find_best_match(
            alice, alice_prefs, [(bob, bob_prefs)], previous_match_ids={bob.id}
        )
        assert match is None

    def test_match_has_pending_a_status(self, alice, bob, alice_prefs, bob_prefs):
        engine = MatchingEngine()
        match = engine.find_best_match(alice, alice_prefs, [(bob, bob_prefs)])
        assert match is not None
        assert match.status == MatchStatus.PENDING_A

    def test_match_has_compatibility_data(self, alice, bob, alice_prefs, bob_prefs):
        engine = MatchingEngine()
        match = engine.find_best_match(alice, alice_prefs, [(bob, bob_prefs)])
        assert match is not None
        assert match.compatibility.overall_score > 0

    def test_threshold_filters_low_matches(self):
        """Users with nothing in common should be below threshold."""
        a = make_user(
            name="A", email="a@x.com", gender=Gender.MALE, dob=date(1990, 1, 1),
            interests=["chess"], values=["logic"], location_city="Tokyo",
            location_lat=35.6762, location_lng=139.6503,
        )
        b = make_user(
            name="B", email="b@x.com", gender=Gender.FEMALE, dob=date(1992, 1, 1),
            interests=["surfing"], values=["freedom"], location_city="Sydney",
            location_lat=-33.8688, location_lng=151.2093,
        )
        pa = make_prefs(a.id, desired_interests=["chess"], desired_values=["logic"])
        pb = make_prefs(b.id, desired_interests=["surfing"], desired_values=["freedom"])
        engine = MatchingEngine(threshold=0.6)
        match = engine.find_best_match(a, pa, [(b, pb)])
        assert match is None


class TestRunCycle:
    def test_cycle_creates_matches(self, alice, bob, alice_prefs, bob_prefs):
        alice.match_cycle_active = True
        bob.match_cycle_active = True
        engine = MatchingEngine()
        cycle = engine.create_cycle(cycle_number=1)
        matches = engine.run_cycle(
            cycle,
            [(alice, alice_prefs), (bob, bob_prefs)],
            {},
        )
        assert len(matches) == 1
        assert matches[0].cycle_id == cycle.id

    def test_cycle_pairs_users(self, alice, bob, alice_prefs, bob_prefs):
        alice.match_cycle_active = True
        bob.match_cycle_active = True
        engine = MatchingEngine()
        cycle = engine.create_cycle(cycle_number=1)
        matches = engine.run_cycle(
            cycle,
            [(alice, alice_prefs), (bob, bob_prefs)],
            {},
        )
        assert len(matches) == 1
        ids = {matches[0].user_a_id, matches[0].user_b_id}
        assert alice.id in ids
        assert bob.id in ids

    def test_cycle_with_odd_number_users(self):
        users = []
        prefs = []
        for i in range(3):
            gender = Gender.MALE if i % 2 == 0 else Gender.FEMALE
            u = make_user(
                name=f"User{i}", email=f"u{i}@x.com",
                gender=gender, dob=date(1990 + i, 1, 1),
                interests=["hiking"],
            )
            u.match_cycle_active = True
            p = make_prefs(u.id)
            users.append((u, p))
            prefs.append(p)

        engine = MatchingEngine()
        cycle = engine.create_cycle(cycle_number=1)
        matches = engine.run_cycle(cycle, users, {})
        # At most 1 match with 3 users
        assert len(matches) <= 1

    def test_cycle_respects_history(self, alice, bob, alice_prefs, bob_prefs):
        alice.match_cycle_active = True
        bob.match_cycle_active = True
        engine = MatchingEngine()
        cycle = engine.create_cycle(cycle_number=2)
        history = {alice.id: {bob.id}, bob.id: {alice.id}}
        matches = engine.run_cycle(
            cycle,
            [(alice, alice_prefs), (bob, bob_prefs)],
            history,
        )
        assert len(matches) == 0
