"""
Модуль расчёта целевой позиции платформы.

Содержит основные методы для расчёта оптимальной позиции платформы на основе
траектории мяча, количества оставшихся кирпичей и целевого кирпича.

Делегирует детали хелперам:
- AIPlayerTargetHelpersMixin — срочность, wall escape, max destruction,
  target selector
- AIPlayerTargetPrecisionMixin — точное прицеливание (последний кирпич,
  few bricks fallback)
"""

from typing import Dict

from ..ai_player_protocol import AIPlayerProtocol
from .target_helpers import AIPlayerTargetHelpersMixin
from .target_precision import AIPlayerTargetPrecisionMixin


class AIPlayerTargetCalculationMixin(
    AIPlayerTargetHelpersMixin,
    AIPlayerTargetPrecisionMixin,
    AIPlayerProtocol,
):
    """Миксин для методов расчёта целевой позиции AIPlayer."""

    def _calculate_target_position(
        self, landing_x: float, ball_y: float, zones: Dict[str, float]
    ) -> int:
        """
        Рассчитывает целевую позицию платформы на основе траектории
        и оставшихся кубиков.

        Args:
            landing_x: Предсказанная X-координата приземления мяча
            ball_y: Y-координата мяча
            zones: Словарь с границами зон

        Returns:
            Оптимальная позиция платформы

        Пороги:
        - time_to_paddle < 5:  raw landing_x
        - time_to_paddle < 12: soft clamp ±paddle_half_width (60px)
        - time_to_paddle >= 12: full brick aiming, no clamp
        """
        urgent_result = self._handle_target_urgency(landing_x, ball_y)
        if urgent_result is not None:
            return urgent_result

        bricks_count = (
            len(self.current_game_state.remaining_bricks)
            if self.current_game_state
            else 0
        )
        ball_speed = (
            self.current_game_state.ball_speed
            if self.current_game_state
            else self.config.ball.default_speed
        )

        current_situation = {
            "bricks_remaining": bricks_count,
            "ball_speed": ball_speed,
            "time_pressure": self._is_time_pressure(),
        }

        if self.learning_system is not None:
            user_rules = self.learning_system.apply_user_prompt_rules(
                current_situation
            )
            _strategy_weights = (
                self.learning_system.get_strategy_recommendation(
                    current_situation
                )
            )
        else:
            user_rules = {}
            _strategy_weights = {}

        precision_priority = (
            user_rules.get("precision_priority", False)
            or bricks_count <= self.config.precision_priority_threshold
            or bricks_count <= 1
        )

        if user_rules.get("destruction_priority", False):
            precision_priority = True

        empty_bounces = self.empty_bounce_tracker.get(
            "consecutive_empty_bounces", 0
        )
        ceiling_bounces = self.empty_bounce_tracker.get(
            "ceiling_bounces", 0
        )
        max_empty = self.empty_bounce_tracker.get(
            "max_empty_bounces", 3
        )
        if empty_bounces >= max_empty or ceiling_bounces >= 2:
            precision_priority = True
            trigger_source = (
                "empty"
                if empty_bounces >= max_empty
                else f"ceiling({ceiling_bounces})"
            )
            self._logger.warning(
                f"[EMPTY BOUNCE RESET] Сброс цели после "
                f"{empty_bounces} пустых "
                f"({trigger_source}). Платформа продолжит движение "
                f"к нормальной цели."
            )

        if precision_priority:
            if not self.current_game_state:
                return self._calculate_fallback_position(
                    landing_x, ball_y, zones, bricks_count
                )
            optimal_position = (
                self.position_calculator
                .calculate_precise_position_for_few_bricks(
                    landing_x, self.current_game_state
                )
            )
            if optimal_position is None and bricks_count <= 3:
                self._logger.warning(
                    f"[PRECISION TARGETING] "
                    f"calculate_precise_position_for_few_bricks "
                    f"вернул None "
                    f"для {bricks_count} кирпичей! "
                    f"Используем fallback с прицеливанием."
                )
            if optimal_position is not None:
                return self._clamp_brick(int(optimal_position))

        wall_result = self._handle_wall_escape(
            landing_x, bricks_count
        )
        if wall_result is not None:
            return wall_result

        max_result = self._handle_max_destruction(
            landing_x, ball_speed, bricks_count
        )
        if max_result is not None:
            return max_result

        selector_result = self._handle_target_selector(
            landing_x, ball_y, zones, bricks_count
        )
        if selector_result is not None:
            return selector_result

        return self._calculate_fallback_position(
            landing_x, ball_y, zones, bricks_count
        )

    def _calculate_position_with_target_brick(
        self,
        landing_x: float,
        ball_y: float,
        zones: Dict[str, float],
        bricks_count: int,
    ) -> int:
        """Рассчитывает позицию с учетом целевого кирпича."""
        if not self.current_game_state:
            return self._calculate_fallback_position(
                landing_x, ball_y, zones, bricks_count
            )
        game_state = self.current_game_state
        target_brick = self.target_selector.find_best_target_brick(
            game_state,
            game_state.paddle_position.y,
            game_state.ball_position.x,
        )

        if target_brick:
            optimal_offset = (
                self.position_calculator.calculate_optimal_offset(
                    landing_x, target_brick, game_state
                )
            )
            self.targeting_system.target_brick = target_brick
            self.targeting_system.optimal_offset = optimal_offset

            paddle_half_width = self.paddle_width / 2
            optimal_position = landing_x - (
                optimal_offset * paddle_half_width
            )

            safe_margin = 30
            min_position = paddle_half_width + safe_margin
            from ..config import PaddleConfig

            boundary_offset = (
                self.config.paddle.boundary_offset
                if hasattr(self, "config")
                else PaddleConfig.boundary_offset
            )
            max_position = (
                self.screen_width
                - paddle_half_width
                - boundary_offset
            )
            optimal_position = max(
                min_position, min(max_position, optimal_position)
            )

            paddle_left_edge = optimal_position - paddle_half_width
            paddle_right_edge = optimal_position + paddle_half_width
            if paddle_left_edge < safe_margin:
                optimal_position = (
                    safe_margin + paddle_half_width
                )
            elif paddle_right_edge > self.screen_width - safe_margin:
                optimal_position = (
                    self.screen_width
                    - safe_margin
                    - paddle_half_width
                )

            if self.learning_system is not None:
                position_preference = (
                    self.learning_system
                    .get_optimal_position_preference(
                        int(optimal_position)
                    )
                )
                if position_preference < 0.4:
                    if (
                        not self.separation_zone_tracker
                        .target_position_set
                    ):
                        for offset in range(
                            self.config.paddle_zone_offset_range[0],
                            self.config.paddle_zone_offset_range[1],
                            self.config.paddle_zone_offset_step,
                        ):
                            test_x = int(optimal_position) + offset
                            if (
                                min_position
                                <= test_x
                                <= max_position
                            ):
                                pref = (
                                    self.learning_system
                                    .get_optimal_position_preference(
                                        test_x
                                    )
                                )
                                if pref > 0.6:
                                    return test_x

            in_separation_zone = (
                zones["separation_zone_start"]
                <= ball_y
                < zones["paddle_zone_start"]
            )
            if (
                in_separation_zone
                and not self.separation_zone_tracker
                .target_position_set
                and self.current_game_state
            ):
                self.separation_zone_tracker.target_position = int(
                    optimal_position
                )
                self.separation_zone_tracker.target_position_set = (
                    True
                )

            if self.current_game_state:
                self._log_paddle_movement(
                    self.current_game_state.paddle_position.x,
                    int(optimal_position),
                    f"Прицеливание в целевой блок "
                    f"(осталось {bricks_count} блоков)",
                    0.8,
                )
            return int(optimal_position)
        else:
            return self._calculate_fallback_position(
                landing_x, ball_y, zones, bricks_count
            )
