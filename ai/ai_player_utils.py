"""
Модуль утилит AIPlayer.

Содержит вспомогательные методы: активация/деактивация, проверки, утилиты.
"""

import logging
from typing import Any, Dict

from .ai_player_protocol import AIPlayerProtocol
from .strategy import PaddleMovementStrategy


class AIPlayerUtilsMixin(AIPlayerProtocol):
    """Миксин для утилитарных методов AIPlayer."""

    # Protocol-compliant stub attributes (initialized elsewhere via
    # composition)
    performance_metrics: Dict[str, Any] = {}  # type: ignore[assignment]
    current_game_stats: Dict[str, Any] = {}  # type: ignore[assignment]

    def activate(self) -> None:
        """
        Активирует AIPlayer для управления игрой.
        """
        self.is_active = True

        # Инициализируем PaddleMovementStrategy при активации
        if self.paddle_movement_strategy is None:
            # PaddleMovementStrategy является Protocol-абстракцией,
            # но на самом деле это композитный класс с множественным наследованием.
            # Конкретная реализация подменяется в AIPlayer через mixin
            # composition.
            self.paddle_movement_strategy = PaddleMovementStrategy(  # type: ignore[abstract]
                screen_width=self.screen_width,
                screen_height=self.screen_height,
                paddle_width=self.paddle_width,
                config=self.config,
                position_optimizer=self.position_optimizer,
                learning_system=self.learning_system,
                zone_handler=self.zone_handler,
                target_tracker=self.target_tracker,
                get_optimal_paddle_position_func=self.get_optimal_paddle_position,
                loop_prevention_system=self.loop_prevention_system,
                smoothness_system=self.smoothness_system,
                separation_zone_tracker=self.separation_zone_tracker,
                logger=self._logger,
                log_paddle_movement_func=self._log_paddle_movement,
                should_log_debug_func=self._should_log_debug,
                trajectory_predictor=self.trajectory_predictor,
                predict_exact_landing_position_func=self._predict_exact_landing_position,
                current_game_state=self.current_game_state,
            )

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Копируем settings_manager из AIPlayer в PaddleMovementStrategy
        # PaddleMovementStrategy наследует AIPlayerLoopPreventionMixin, но является отдельным объектом.
        # Без этой копии _get_setting() будет падать с RuntimeError
        # ("settings_manager не передан").
        if hasattr(self, "settings_manager"):
            self.paddle_movement_strategy.settings_manager = (
                self.settings_manager
            )

        self._logger.info("AIPlayer активирован. Начинаем управление игрой...")

    def deactivate(self) -> None:
        """
        Деактивирует AIPlayer.
        """
        self.is_active = False
        self._logger.info("AIPlayer деактивирован.")

    def _should_log_debug(self) -> bool:
        """
        Проверяет, нужно ли логировать отладочную информацию в текущем кадре.

        Проверяет уровень логирования логгера (не зависит от debug_mode).
        Логирование настраивается ТОЛЬКО в logging_config.py.

        ВАЖНО: Если уровень логгера DEBUG или ниже, возвращает True всегда
        (без интервального ограничения), так как пользователь явно установил
        DEBUG уровень и хочет видеть все сообщения.

        Returns:
            True, если нужно логировать, False иначе
        """
        # Получаем эффективный уровень логгера (с учетом родительских логгеров)
        effective_level = self._logger.getEffectiveLevel()

        # Проверяем уровень логирования логгера, а не debug_mode
        # Если эффективный уровень выше DEBUG - не логируем DEBUG сообщения
        return effective_level <= logging.DEBUG

    def is_ball_moving_towards_paddle(self) -> bool:
        """Проверяет, движется ли мяч к платформе (вниз)."""
        if not self.current_game_state:
            return False
        return self.current_game_state.is_ball_falling()
