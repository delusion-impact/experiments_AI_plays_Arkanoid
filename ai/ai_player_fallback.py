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


    def _is_time_pressure(self) -> bool:
        """
        Проверяет, есть ли временное давление (мало времени или много блоков осталось).

        Returns:
            True, если есть временное давление.
        """
        if not self.current_game_state:
            return False

        bricks_count = len(self.current_game_state.remaining_bricks)

        # Временное давление возникает при большом количестве оставшихся блоков
        # или при малом количестве времени (если есть таймер)
        time_pressure_threshold = 30  # Блоков

        return bricks_count > time_pressure_threshold

