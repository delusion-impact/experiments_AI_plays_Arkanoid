"""
Модуль кэширования AIPlayer.

Содержит методы для работы с кэшем карты кирпичей и статистикой использования.
"""

from typing import Any, Dict

from .ai_player_protocol import AIPlayerProtocol


class AIPlayerCacheMixin(AIPlayerProtocol):
    """Миксин для методов кэширования AIPlayer."""
