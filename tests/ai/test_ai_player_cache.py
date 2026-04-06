"""
Тесты для модуля ai_player_cache.py
"""

from ai.ai_player_cache import AIPlayerCacheMixin
from game.game_state_container import GameStateContainer


class TestAIPlayerCacheMixin:
    """Тесты для миксина AIPlayerCacheMixin."""
    
    def setup_method(self):
        """Подготовка перед каждым тестом: сброс глобального состояния."""
        GameStateContainer().reset_all()

    def test_get_brick_cache_stats_no_cache(self):
        """Тест получения статистики кэша без использования."""

        class TestPlayer(AIPlayerCacheMixin):
            def __init__(self):
                pass

        player = TestPlayer()
        stats = player.get_brick_cache_stats()

        assert stats["hits"] == 0
        assert stats["misses"] == 0
        assert stats["total"] == 0
        assert stats["hit_rate"] == 0.0

    def test_get_brick_cache_stats_with_hits(self):
        """Тест получения статистики кэша с попаданиями."""
        
        state = GameStateContainer()
        state.ai.brick_cache_hits = 10
        state.ai.brick_cache_misses = 5

        class TestPlayer(AIPlayerCacheMixin):
            def __init__(self):
                pass

        player = TestPlayer()
        stats = player.get_brick_cache_stats()

        assert stats["hits"] == 10
        assert stats["misses"] == 5
        assert stats["total"] == 15
        assert stats["hit_rate"] == 10 / 15

    def test_get_brick_cache_stats_perfect_hit_rate(self):
        """Тест статистики с идеальным hit rate."""
        
        state = GameStateContainer()
        state.ai.brick_cache_hits = 20
        state.ai.brick_cache_misses = 0

        class TestPlayer(AIPlayerCacheMixin):
            def __init__(self):
                pass

        player = TestPlayer()
        stats = player.get_brick_cache_stats()

        assert stats["hit_rate"] == 1.0
