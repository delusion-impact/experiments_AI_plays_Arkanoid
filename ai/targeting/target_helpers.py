"""
Вспомогательные методы для расчёта целевой позиции.

Содержит хелперы: срочность, wall escape, max destruction,
target selector и обеспечение безопасной позиции.
"""

from typing import Optional

from ..ai_player_protocol import AIPlayerProtocol


class AIPlayerTargetHelpersMixin(AIPlayerProtocol):
    """Миксин вспомогательных методов для расчёта целевой позиции."""

    _target_urgent_min_x: Optional[int]
    _target_urgent_max_x: Optional[int]

    def _handle_target_urgency(
        self, landing_x: float, ball_y: float
    ) -> Optional[int]:
        """
        Обрабатывает срочность: если мяч уже близко к платформе.

        Устанавливает _target_urgent_min_x / _target_urgent_max_x
        для мягкого clamp'а или возвращает raw landing_x при time_to_paddle < 5.

        Args:
            landing_x: Предсказанная X-координата приземления мяча
            ball_y: Y-координата мяча

        Returns:
            int(raw landing_x) если мяч очень близко, иначе None
        """
        _paddle_half = getattr(self, "paddle_width", 120) / 2
        if self.current_game_state:
            paddle_y = self.current_game_state.paddle_position.y
            vel_y = self.current_game_state.ball_velocity.y
            if vel_y > 0:
                time_to_paddle = (paddle_y - ball_y) / vel_y
                if time_to_paddle < 5:
                    self._logger.debug(
                        f"[TARGET URGENT] Мяч близко к платформе "
                        f"(time_to_paddle={time_to_paddle:.1f}), "
                        f"используем raw landing_x={landing_x:.0f} "
                        f"без brick aiming"
                    )
                    return int(landing_x)
                elif time_to_paddle < 12:
                    max_deviation = int(_paddle_half)
                    self._target_urgent_min_x = (
                        int(landing_x) - max_deviation
                    )
                    self._target_urgent_max_x = (
                        int(landing_x) + max_deviation
                    )
                else:
                    self._target_urgent_min_x = None
                    self._target_urgent_max_x = None
            else:
                self._target_urgent_min_x = None
                self._target_urgent_max_x = None
        return None

    def _clamp_brick(self, val: int) -> int:
        """
        Применяет urgent clamp к значению, если он активен.

        Args:
            val: Исходное значение

        Returns:
            Ограниченное значение или исходное если clamp не активен
        """
        urgent_min_x = getattr(self, "_target_urgent_min_x", None)
        urgent_max_x = getattr(self, "_target_urgent_max_x", None)
        if urgent_min_x is not None:
            upper_bound = urgent_max_x if urgent_max_x is not None else val
            val = max(urgent_min_x, min(upper_bound, val))
        return val

    def _handle_wall_escape(
        self, landing_x: float, bricks_count: int
    ) -> Optional[int]:
        """
        Если платформа у стены и блоков мало — отодвигает от стены.

        Args:
            landing_x: Предсказанная X-координата приземления мяча
            bricks_count: Количество оставшихся кирпичей

        Returns:
            Позицию отодвигания от стены или None
        """
        paddle_half = (
            self.paddle_width / 2 if hasattr(self, "paddle_width") else 60
        )
        if bricks_count <= 15 and self.current_game_state:
            paddle_x = self.current_game_state.paddle_position.x
            near_left_wall = paddle_x < paddle_half * 3
            near_right_wall = (
                paddle_x > self.screen_width - paddle_half * 3
            )
            if near_left_wall or near_right_wall:
                min_brick_dist = float("inf")
                best_brick_center = None
                for brick in self.current_game_state.remaining_bricks:
                    brick_cx = (
                        getattr(brick, "x", 0)
                        + getattr(brick, "width", 60) / 2
                    )
                    dist = abs(brick_cx - paddle_x)
                    if dist < min_brick_dist:
                        min_brick_dist = dist
                        best_brick_center = brick_cx
                if best_brick_center is not None:
                    brick_target = int(best_brick_center)
                    wall_escape = max(
                        paddle_half + 60,
                        min(
                            brick_target,
                            self.screen_width - paddle_half - 60,
                        ),
                    )
                    self._logger.debug(
                        f"[WALL ESCAPE] Платформа у стены "
                        f"({paddle_x:.0f}), "
                        f"ближайший блок x={best_brick_center:.0f}, "
                        f"отодвигаем к {wall_escape}"
                    )
                    return int(wall_escape)
        return None

    def _handle_max_destruction(
        self,
        landing_x: float,
        ball_speed: int,
        bricks_count: int,
    ) -> Optional[int]:
        """
        Стратегия максимизации разрушений для ≤15 блоков.

        Args:
            landing_x: Предсказанная X-координата приземления мяча
            ball_speed: Скорость мяча
            bricks_count: Количество оставшихся кирпичей

        Returns:
            Позицию для max destruction или None
        """
        if bricks_count <= 15:
            if not self.current_game_state:
                return None
            optimal_position = (
                self.position_calculator
                .calculate_position_for_max_destruction(
                    landing_x, self.current_game_state
                )
            )
            if optimal_position is not None and self.current_game_state:
                action_plan = {
                    "ball_speed": ball_speed,
                    "movement_distance": abs(
                        optimal_position
                        - self.current_game_state.paddle_position.x
                    ),
                    "confidence": self.config.confidence_default,
                }
                success_prob = 1.0
                if self.learning_system is not None:
                    success_prob = (
                        self.learning_system
                        .predict_success_probability(action_plan)
                    )
                if (
                    success_prob
                    > self.config.success_probability_threshold
                ):
                    safe_margin = 30
                    paddle_half_width = self.paddle_width / 2
                    min_position = paddle_half_width + safe_margin
                    max_position = (
                        self.screen_width
                        - paddle_half_width
                        - safe_margin
                        - self.config.paddle.boundary_offset
                    )
                    optimal_position = (
                        self._ensure_safe_paddle_position(
                            float(optimal_position), landing_x
                        )
                    )
                    optimal_position = max(
                        min_position,
                        min(max_position, int(optimal_position)),
                    )
                    return self._clamp_brick(int(optimal_position))
        return None

    def _handle_target_selector(
        self,
        landing_x: float,
        ball_y: float,
        zones: dict,
        bricks_count: int,
    ) -> Optional[int]:
        """
        Выбирает целевой кирпич через target_selector
        и рассчитывает позицию.

        Args:
            landing_x: Предсказанная X-координата приземления мяча
            ball_y: Y-координата мяча
            zones: Словарь с границами зон
            bricks_count: Количество оставшихся кирпичей

        Returns:
            Позицию прицеливания или None
        """
        if not self.current_game_state:
            return None
        game_state = self.current_game_state
        target_brick = self.target_selector.find_best_target_brick(
            game_state,
            game_state.paddle_position.y,
            game_state.ball_position.x,
        )
        if target_brick:
            optimal_position = (
                self.position_calculator
                .calculate_position_with_target_brick(
                    landing_x, target_brick, game_state, zones
                )
            )
            if optimal_position is not None:
                safe_margin = 30
                paddle_half_width = self.paddle_width / 2
                min_position = paddle_half_width + safe_margin
                max_position = (
                    self.screen_width
                    - paddle_half_width
                    - safe_margin
                    - self.config.paddle.boundary_offset
                )
                optimal_position = self._ensure_safe_paddle_position(
                    float(optimal_position), landing_x
                )
                optimal_position = max(
                    min_position,
                    min(max_position, int(optimal_position)),
                )
                return self._clamp_brick(int(optimal_position))
        return None

    def _ensure_safe_paddle_position(
        self, paddle_center_x: float, landing_x: float
    ) -> float:
        """
        Обеспечивает позицию платформы в пределах экрана.
        Больше НЕ ограничивает расстояние до краёв платформы —
        AI должен иметь доступ ко всей ширине для прицеливания.

        Args:
            paddle_center_x: Предлагаемая позиция центра платформы
            landing_x: X-координата приземления мяча (не используется,
                       оставлен для совместимости сигнатуры)

        Returns:
            Безопасная позиция в пределах экрана
        """
        paddle_half_width = self.paddle_width / 2
        safe_margin = 15
        min_position = paddle_half_width + safe_margin
        max_position = (
            self.screen_width
            - paddle_half_width
            - safe_margin
            - self.config.paddle.boundary_offset
        )
        paddle_center_x = max(
            min_position, min(max_position, paddle_center_x)
        )
        return paddle_center_x
