"""
Методы точного прицеливания.

Содержит fallback для малого количества кирпичей
и _calculate_precision_position — оркестратор.
"""

from typing import Any, Dict, Optional

from ..ai_player_protocol import AIPlayerProtocol
from .target_precision_single import (
    AIPlayerTargetPrecisionSingleBrickMixin,
)


class AIPlayerTargetPrecisionMixin(
    AIPlayerTargetPrecisionSingleBrickMixin,
):
    """Миксин точных методов прицеливания."""

    def _handle_few_bricks_fallback(
        self,
        landing_x: float,
        ball_y: float,
        zones: Dict[str, float],
        bricks_count: int,
        ball_speed: int,
        user_rules: Dict[str, Any],
    ) -> Optional[int]:
        """
        Fallback для точного прицеливания при нескольких кирпичах.

        Пытается использовать calculate_precise_position_for_few_bricks,
        затем _force_target_brick_from_coordinates, затем упрощённый расчёт.

        Args:
            landing_x: Предсказанная X-координата приземления мяча
            ball_y: Y-координата мяча
            zones: Словарь с границами зон
            bricks_count: Количество оставшихся кирпичей
            ball_speed: Скорость мяча
            user_rules: Правила из промпта

        Returns:
            Позицию для точного прицеливания или None
        """
        optimal_position = (
            self.position_calculator
            .calculate_precise_position_for_few_bricks(
                landing_x, self.current_game_state
            )
        )
        if optimal_position is None:
            if self.targeting_system.brick_coordinates:
                optimal_position = (
                    self._force_target_brick_from_coordinates(
                        landing_x
                    )
                )
                if optimal_position is not None:
                    self._logger.warning(
                        f"[PRECISION FALLBACK] Используем "
                        f"_force_target_brick_from_coordinates "
                        f"для {bricks_count} кирпичей"
                    )
            else:
                if (
                    self.current_game_state
                    and self.current_game_state.remaining_bricks
                ):
                    bricks = self.current_game_state.remaining_bricks
                    closest_brick = min(
                        bricks,
                        key=lambda b: (
                            self.current_game_state.paddle_position.y
                            - getattr(b, "y", 0),
                            abs(
                                (
                                    getattr(b, "x", 0)
                                    + getattr(b, "width", 60) / 2
                                )
                                - landing_x
                            ),
                        ),
                    )
                    brick_center_x = (
                        getattr(closest_brick, "x", 0)
                        + getattr(closest_brick, "width", 60) / 2
                    )
                    paddle_half_width = self.paddle_width / 2
                    dx = brick_center_x - landing_x
                    required_offset = max(
                        -1.5,
                        min(
                            1.5, dx / (paddle_half_width * 1.5)
                        ),
                    )
                    optimal_position = landing_x - (
                        required_offset * paddle_half_width
                    )
                    min_position = paddle_half_width + 30
                    max_position = (
                        self.screen_width
                        - paddle_half_width
                        - 30
                        - self.config.paddle.boundary_offset
                    )
                    optimal_position = max(
                        min_position,
                        min(max_position, optimal_position),
                    )
                    self._logger.warning(
                        f"[PRECISION FALLBACK] Используем "
                        f"упрощенный расчет "
                        f"для {bricks_count} кирпичей, "
                        f"brick_center_x={brick_center_x:.0f}, "
                        f"optimal_position={optimal_position:.0f}"
                    )
        if optimal_position is not None:
            if not self.current_game_state:
                return None
            action_plan = {
                "ball_speed": ball_speed,
                "movement_distance": abs(
                    optimal_position
                    - self.current_game_state.paddle_position.x
                ),
                "confidence": 0.8,
            }
            success_prob = 1.0
            if self.learning_system is not None:
                success_prob = (
                    self.learning_system
                    .predict_success_probability(action_plan)
                )
            if (
                success_prob
                > self.config.low_success_probability_threshold
                or bricks_count
                <= self.config.precision_priority_threshold
            ):
                in_separation_zone = (
                    zones["separation_zone_start"]
                    <= ball_y
                    < zones["paddle_zone_start"]
                )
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
                if in_separation_zone:
                    self._set_target_position_if_needed(
                        int(optimal_position), "few_bricks"
                    )
                if (
                    user_rules.get("use_movement_log", True)
                    and self.current_game_state
                ):
                    brick_coords = [
                        f"({b.get('x', 0):.0f},"
                        f"{b.get('y', 0):.0f})"
                        for b in self.targeting_system
                        .brick_coordinates
                    ]
                    self._log_paddle_movement(
                        self.current_game_state.paddle_position.x,
                        int(optimal_position),
                        f"Точное прицеливание "
                        f"в {bricks_count} блоков. "
                        f"Координаты: "
                        f"{', '.join(brick_coords[:5])}",
                        0.9,
                    )
                return int(optimal_position)
        return None

    def _calculate_precision_position(
        self,
        landing_x: float,
        ball_y: float,
        zones: Dict[str, float],
        bricks_count: int,
        ball_speed: int,
        user_rules: Dict[str, Any],
    ) -> int:
        """
        Рассчитывает точную позицию для малого количества блоков.

        Args:
            landing_x: Предсказанная X-координата приземления мяча
            ball_y: Y-координата мяча
            zones: Словарь с границами зон
            bricks_count: Количество оставшихся кирпичей
            ball_speed: Скорость мяча
            user_rules: Правила из промпта

        Returns:
            Оптимальная позиция платформы
        """
        if not self.current_game_state:
            return self._calculate_fallback_position(
                landing_x, ball_y, zones, bricks_count
            )
        result = self._handle_single_brick_precision(
            landing_x, ball_y, zones, bricks_count,
            ball_speed, user_rules,
        )
        if result is not None:
            return result
        result = self._handle_few_bricks_fallback(
            landing_x, ball_y, zones, bricks_count,
            ball_speed, user_rules,
        )
        if result is not None:
            return result
        return self._calculate_fallback_position(
            landing_x, ball_y, zones, bricks_count
        )
