"""
Tests for TrajectoryCache module.
"""

from typing import Any
from unittest.mock import MagicMock

import pygame
import pytest

from ai.game_state import GameState, Point
from ai.trajectory.trajectory_cache import TrajectoryCache


def _make_state(
    ball: Point | None = None,
    velocity: Point | None = None,
    paddle: Point | None = None,
    bricks: Any = None,
) -> GameState:
    return GameState(
        ball_position=ball or Point(400, 300),
        ball_velocity=velocity or Point(5, -5),
        paddle_position=paddle or Point(400, 550),
        paddle_width=120,
        remaining_bricks=bricks if bricks is not None else [],
        game_score=0,
        game_time=0,
        ball_speed=5,
    )


class TestTrajectoryCacheInit:
    """Tests for TrajectoryCache initialization."""

    def test_default_max_size(self) -> None:
        """Should create cache with default max_size=200."""
        cache = TrajectoryCache()
        assert cache._max_size == 200

    def test_custom_max_size(self) -> None:
        """Should create cache with custom max_size."""
        cache = TrajectoryCache(max_size=50)
        assert cache._max_size == 50

    def test_initial_caches_are_empty(self) -> None:
        """All three internal caches should start empty."""
        cache = TrajectoryCache()
        assert len(cache._trajectory_cache) == 0
        assert len(cache._intersection_cache) == 0
        assert len(cache._after_bounce_cache) == 0


class TestTrajectoryCacheStoreAndGet:
    """Tests for storing and retrieving cached values."""

    @pytest.fixture
    def cache(self) -> TrajectoryCache:
        return TrajectoryCache(max_size=10)

    def test_store_and_get_trajectory(self, cache: TrajectoryCache) -> None:
        """Should store and retrieve trajectory by key."""
        trajectory = [MagicMock(), MagicMock()]
        cache.store_trajectory("key1", trajectory)
        result = cache.get_trajectory("key1")
        assert result is trajectory

    def test_store_and_get_intersection(self, cache: TrajectoryCache) -> None:
        """Should store and retrieve intersection by key."""
        point = MagicMock()
        cache.store_intersection("key1", point)
        result = cache.get_intersection("key1")
        assert result is point

    def test_store_and_get_after_bounce(self, cache: TrajectoryCache) -> None:
        """Should store and retrieve after-bounce trajectory by key."""
        trajectory = [MagicMock(), MagicMock()]
        cache.store_after_bounce("key1", trajectory)
        result = cache.get_after_bounce("key1")
        assert result is trajectory

    def test_get_missing_trajectory(self, cache: TrajectoryCache) -> None:
        """Should return None for missing trajectory key."""
        result = cache.get_trajectory("nonexistent")
        assert result is None

    def test_get_missing_intersection(self, cache: TrajectoryCache) -> None:
        """Should return None for missing intersection key."""
        result = cache.get_intersection("nonexistent")
        assert result is None

    def test_get_missing_after_bounce(self, cache: TrajectoryCache) -> None:
        """Should return None for missing after-bounce key."""
        result = cache.get_after_bounce("nonexistent")
        assert result is None

    def test_store_none_intersection(self, cache: TrajectoryCache) -> None:
        """Should store None intersection (valid value)."""
        cache.store_intersection("no_intersection", None)
        result = cache.get_intersection("no_intersection")
        assert result is None

    def test_store_overwrites_existing(self, cache: TrajectoryCache) -> None:
        """Storing same key should overwrite previous value."""
        old_traj = [MagicMock()]
        new_traj = [MagicMock(), MagicMock()]
        cache.store_trajectory("key1", old_traj)
        cache.store_trajectory("key1", new_traj)
        result = cache.get_trajectory("key1")
        assert result is new_traj


class TestTrajectoryCacheEviction:
    """Tests for cache eviction when max_size is exceeded."""

    def test_evicts_oldest_when_over_max_size(self) -> None:
        """Should evict oldest entries when cache exceeds max_size."""
        cache = TrajectoryCache(max_size=4)
        for i in range(5):
            cache.store_trajectory(f"key{i}", [MagicMock()])
        # With max_size=4, storing 5th triggers eviction of 4//4=1 entry
        # key0 evicted, keys 1-4 remain
        assert cache.get_trajectory("key0") is None
        for i in range(1, 5):
            assert cache.get_trajectory(f"key{i}") is not None

    def test_eviction_per_cache_independent(self) -> None:
        """Each cache type should evict independently."""
        cache = TrajectoryCache(max_size=4)
        cache.store_trajectory("t1", [MagicMock()])
        cache.store_intersection("i1", MagicMock())
        cache.store_trajectory("t2", [MagicMock()])
        cache.store_trajectory("t3", [MagicMock()])
        cache.store_trajectory("t4", [MagicMock()])
        cache.store_trajectory(
            "t5", [MagicMock()]
        )  # 5 > max_size=4 triggers eviction
        assert cache.get_trajectory("t1") is None  # evicted
        assert cache.get_trajectory("t2") is not None  # kept
        assert (
            cache.get_intersection("i1") is not None
        )  # separate cache, not evicted
        assert (
            cache.get_intersection("i1") is not None
        )  # still present (separate cache)

    def test_no_eviction_at_max_size(self) -> None:
        """Should keep all entries when at exactly max_size."""
        cache = TrajectoryCache(max_size=3)
        for i in range(3):
            cache.store_trajectory(f"key{i}", [MagicMock()])
        for i in range(3):
            assert cache.get_trajectory(f"key{i}") is not None


class TestTrajectoryCacheClear:
    """Tests for cache clear operation."""

    def test_clear_all_caches(self) -> None:
        """Clear should empty all three internal caches."""
        cache = TrajectoryCache(max_size=10)
        cache.store_trajectory("t1", [MagicMock()])
        cache.store_intersection("i1", MagicMock())
        cache.store_after_bounce("a1", [MagicMock()])
        cache.clear()
        assert cache.get_trajectory("t1") is None
        assert cache.get_intersection("i1") is None
        assert cache.get_after_bounce("a1") is None

    def test_clear_empty_cache(self) -> None:
        """Clearing an empty cache should not raise."""
        cache = TrajectoryCache()
        cache.clear()  # should not raise


class TestTrajectoryCacheKeyCreation:
    """Tests for static key creation methods."""

    @pytest.fixture
    def mock_game_state(self) -> MagicMock:
        gs = MagicMock()
        gs.ball_position.x = 100.0
        gs.ball_position.y = 200.0
        gs.ball_velocity.vx = 3.0
        gs.ball_velocity.vy = -5.0
        return gs

    def test_create_trajectory_key_format(
        self, mock_game_state: MagicMock
    ) -> None:
        """Should create a deterministic string key for trajectory."""
        key = TrajectoryCache.create_trajectory_key(mock_game_state, 100)
        assert isinstance(key, str)
        assert len(key) > 0
        assert "100" in key or "200" in key or "3.0" in key or "-5.0" in key

    def test_create_intersection_key_format(
        self, mock_game_state: MagicMock
    ) -> None:
        """Should create a string key for intersection lookup."""
        key = TrajectoryCache.create_intersection_key(mock_game_state, 550.0)
        assert isinstance(key, str)
        assert len(key) > 0

    def test_create_after_bounce_key_format(
        self, mock_game_state: MagicMock
    ) -> None:
        """Should create a string key for after-bounce lookup."""
        bounce_point = MagicMock()
        bounce_point.x = 300.0
        bounce_point.y = 500.0
        key = TrajectoryCache.create_after_bounce_key(
            mock_game_state, bounce_point, 350.0
        )
        assert isinstance(key, str)
        assert len(key) > 0

    def test_key_deterministic_for_same_state(
        self, mock_game_state: MagicMock
    ) -> None:
        """Same game state should produce same trajectory key."""
        key1 = TrajectoryCache.create_trajectory_key(mock_game_state, 100)
        key2 = TrajectoryCache.create_trajectory_key(mock_game_state, 100)
        assert key1 == key2

    def test_key_changes_for_different_state(
        self, mock_game_state: MagicMock
    ) -> None:
        """Different game state should produce different key."""
        key1 = TrajectoryCache.create_trajectory_key(mock_game_state, 100)
        mock_game_state.ball_position.x = 999.0
        key2 = TrajectoryCache.create_trajectory_key(mock_game_state, 100)
        assert key1 != key2


class TestTrajectoryCacheEdgeCases:
    """Tests for edge cases."""

    def test_zero_max_size_no_eviction_needed(self) -> None:
        """Cache with max_size=0 triggers eviction of 0//4=0, so entry stays."""
        cache = TrajectoryCache(max_size=0)
        cache.store_trajectory("key", [MagicMock()])
        # Entry stays because eviction removes 0 entries
        assert cache.get_trajectory("key") is not None

    def test_negative_max_size(self) -> None:
        """Cache with negative max_size evicts negative count (0)."""
        cache = TrajectoryCache(max_size=-1)
        cache.store_trajectory("key", [MagicMock()])
        assert cache.get_trajectory("key") is not None

    def test_empty_trajectory_list(self) -> None:
        """Should store and retrieve empty trajectory list."""
        cache = TrajectoryCache(max_size=10)
        cache.store_trajectory("empty", [])
        result = cache.get_trajectory("empty")
        assert result == []

    @pytest.mark.parametrize(
        "cache_type,store,get",
        [
            (
                "trajectory",
                lambda c, k, v: c.store_trajectory(k, v),
                lambda c, k: c.get_trajectory(k),
            ),
            (
                "intersection",
                lambda c, k, v: c.store_intersection(k, v),
                lambda c, k: c.get_intersection(k),
            ),
            (
                "after_bounce",
                lambda c, k, v: c.store_after_bounce(k, v),
                lambda c, k: c.get_after_bounce(k),
            ),
        ],
    )
    def test_all_cache_types(
        self, cache_type: str, store: Any, get: Any
    ) -> None:
        """All three cache types should handle store/get uniformly."""
        cache = TrajectoryCache(max_size=5)
        value = MagicMock()
        store(cache, "test_key", value)
        result = get(cache, "test_key")
        assert result is value


class TestTrajectoryCacheStateHash:
    """Tests for state-hash based cache keys."""

    def test_state_hash_deterministic(self) -> None:
        state = _make_state()
        assert TrajectoryCache.create_state_hash(
            state
        ) == TrajectoryCache.create_state_hash(state)

    def test_state_hash_includes_brick_layout(self) -> None:
        """Одинаковое количество блоков, но разная раскладка -> разный хеш."""
        first = _make_state(
            bricks=[pygame.Rect(0, 0, 60, 20), pygame.Rect(60, 0, 60, 20)]
        )
        second = _make_state(
            bricks=[pygame.Rect(0, 0, 60, 20), pygame.Rect(0, 30, 60, 20)]
        )
        assert len(first.remaining_bricks) == len(second.remaining_bricks)
        assert TrajectoryCache.create_state_hash(
            first
        ) != TrajectoryCache.create_state_hash(second)

    def test_state_hash_includes_paddle_position(self) -> None:
        first = _make_state(paddle=Point(400, 550))
        second = _make_state(paddle=Point(300, 550))
        assert TrajectoryCache.create_state_hash(
            first
        ) != TrajectoryCache.create_state_hash(second)

    def test_state_hash_includes_ball_velocity(self) -> None:
        first = _make_state(velocity=Point(5, -5))
        second = _make_state(velocity=Point(-5, -5))
        assert TrajectoryCache.create_state_hash(
            first
        ) != TrajectoryCache.create_state_hash(second)

    def test_trajectory_key_changes_with_brick_layout(self) -> None:
        first = _make_state(bricks=[pygame.Rect(0, 0, 60, 20)])
        second = _make_state(bricks=[pygame.Rect(120, 0, 60, 20)])
        key1 = TrajectoryCache.create_trajectory_key(first, 100)
        key2 = TrajectoryCache.create_trajectory_key(second, 100)
        assert key1 != key2

    def test_intersection_key_changes_with_paddle_y(self) -> None:
        state = _make_state()
        key1 = TrajectoryCache.create_intersection_key(state, 550.0)
        key2 = TrajectoryCache.create_intersection_key(state, 500.0)
        assert key1 != key2

    def test_cache_reuses_result_for_same_state(self) -> None:
        cache = TrajectoryCache(max_size=10)
        state = _make_state(bricks=[pygame.Rect(0, 0, 60, 20)])
        key = TrajectoryCache.create_trajectory_key(state, 100)
        sentinel = [Point(1, 2)]
        cache.store_trajectory(key, sentinel)
        assert cache.get_trajectory(key) is sentinel
