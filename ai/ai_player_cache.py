"""
Модуль кэширования AIPlayer.

Содержит методы работы с кэшем кирпичей и статистикой кэша.
"""

from typing import Any, Dict

from .ai_player_protocol import AIPlayerProtocol


class AIPlayerCacheMixin(AIPlayerProtocol):
    """Миксин для методов кэширования AIPlayer."""

    def get_brick_cache_stats(self) -> Dict[str, Any]:
        """
        Возвращает статистику использования кэша карты кирпичей.

        Returns:
            Словарь со статистикой: hits, misses, hit_rate
        """
        from game.game_state_container import game_state
        
        total = game_state.ai.brick_cache_hits + game_state.ai.brick_cache_misses
        hit_rate = game_state.ai.brick_cache_hits / total if total > 0 else 0.0
        return {
            "hits": game_state.ai.brick_cache_hits,
            "misses": game_state.ai.brick_cache_misses,
            "total": total,
            "hit_rate": hit_rate,
        }
