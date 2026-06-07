"""
Тесты для модуля ai_player_cache.py
"""

from ai.ai_player_cache import AIPlayerCacheMixin
from ai.targeting.targeting_main import AIPlayerTargetingMixin


class TestAIPlayerCacheMixin:
    """Тесты для миксина AIPlayerCacheMixin."""

    def _make_player(self):
        class TestPlayer(AIPlayerCacheMixin, AIPlayerTargetingMixin):
            def __init__(self):
                self._brick_cache_stats = {"hits": 0, "misses": 0}

        return TestPlayer()

    def test_get_brick_cache_stats_no_cache(self):
        player = self._make_player()
        stats = player.get_brick_cache_stats()

        assert stats["hits"] == 0
        assert stats["misses"] == 0
        assert stats["total"] == 0
        assert stats["hit_rate"] == 0.0

    def test_get_brick_cache_stats_with_hits(self):
        player = self._make_player()
        player._brick_cache_stats["hits"] = 10
        player._brick_cache_stats["misses"] = 5

        stats = player.get_brick_cache_stats()

        assert stats["hits"] == 10
        assert stats["misses"] == 5
        assert stats["total"] == 15
        assert stats["hit_rate"] == 10 / 15

    def test_get_brick_cache_stats_perfect_hit_rate(self):
        player = self._make_player()
        player._brick_cache_stats["hits"] = 20
        player._brick_cache_stats["misses"] = 0

        stats = player.get_brick_cache_stats()

        assert stats["hit_rate"] == 1.0
