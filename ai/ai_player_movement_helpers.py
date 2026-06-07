"""
Модуль вспомогательных методов движения AIPlayer.

Содержит вспомогательные методы для выполнения и валидации движения платформы.
"""

from .ai_player_protocol import AIPlayerProtocol


class AIPlayerMovementHelpersMixin(AIPlayerProtocol):
    """Миксин для вспомогательных методов движения AIPlayer."""

    def move_paddle_towards(self, current_x: int, paddle_speed: int) -> int:
        """
        Двигает платформу к оптимальной позиции.

        Args:
            current_x: Текущая X-координата платформы.
            paddle_speed: Базовая скорость движения платформы.

        Returns:
            Смещение платформы (-1, 0, 1).
        """
        # Проверяем условия для движения
        if not self._validate_movement_conditions(current_x, paddle_speed):
            return self._fallback_movement(current_x)

        # Выполняем стратегию движения
        return self._execute_movement_strategy(current_x, paddle_speed)

    def _execute_movement_strategy(
        self, current_x: int, paddle_speed: int
    ) -> int:
        """
        Выполняет стратегию движения платформы.

        Args:
            current_x: Текущая X-координата платформы.
            paddle_speed: Базовая скорость движения платформы.

        Returns:
            Смещение платформы (-1, 0, 1).
        """
        # Проверяем, что стратегия инициализирована
        if self.paddle_movement_strategy is None:
            self._logger.warning(
                "[AI_PLAYER_MOVE] paddle_movement_strategy не инициализирован, используем fallback"
            )
            return self._fallback_movement(current_x)

        # ТЕСТ: Логируем вызов стратегии
        self._logger.debug(
            f"[AI_PLAYER_MOVE] Вызываем paddle_movement_strategy.move_paddle_towards: current_x={current_x}, paddle_speed={paddle_speed}"
        )
        # Обновляем current_game_state в стратегии
        self.paddle_movement_strategy.current_game_state = (
            self.current_game_state
        )
        result = self.paddle_movement_strategy.move_paddle_towards(
            current_x, paddle_speed
        )
        self._logger.debug(
            f"[AI_PLAYER_MOVE] paddle_movement_strategy вернул: {result}"
        )

        self.current_game_stats["total_moves"] += 1
        return result

    def _validate_movement_conditions(
        self, current_x: int, paddle_speed: int
    ) -> bool:
        """
        Проверяет условия для движения платформы.

        Args:
            current_x: Текущая X-координата платформы.
            paddle_speed: Базовая скорость движения платформы.

        Returns:
            True, если движение возможно, False иначе.
        """
        if not self.current_game_state or not self.is_active:
            self._logger.debug(
                f"[PADDLE DEBUG] move_paddle_towards: current_game_state={self.current_game_state is not None}, is_active={self.is_active}"
            )
            return False
        return True
