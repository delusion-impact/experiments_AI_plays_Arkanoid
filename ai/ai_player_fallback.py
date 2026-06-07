"""
Модуль fallback логики AIPlayer.

Содержит методы для резервных стратегий движения и проверки временного давления.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from .ai_player_protocol import AIPlayerProtocol

if TYPE_CHECKING:
    from .ai_player_models import TargetingSystem
    from .game_state import GameState


class AIPlayerFallbackMixin(AIPlayerProtocol):
    """Миксин для методов fallback логики AIPlayer."""

    # Аннотации типов для статического анализатора
    current_game_state: Optional["GameState"]
    screen_width: int
    paddle_width: int
    targeting_system: "TargetingSystem"
