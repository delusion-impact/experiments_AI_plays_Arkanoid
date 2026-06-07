"""
Модуль fallback расчёта целевой позиции платформы.

Содержит методы для резервного расчёта позиции платформы, когда нет явной цели,
а также методы установки целевой позиции.
"""

from typing import Dict

from ..ai_player_protocol import AIPlayerProtocol


class AIPlayerTargetFallbackMixin(AIPlayerProtocol):
    """Миксин для fallback методов расчёта целевой позиции AIPlayer."""

    def _calculate_fallback_position(
        self,
        landing_x: float,
        ball_y: float,
        zones: Dict[str, float],
        bricks_count: int,
    ) -> int:
        """Рассчитывает резервную позицию, когда нет явной цели."""
        in_separation_zone = (
            zones["separation_zone_start"]
            <= ball_y
            < zones["paddle_zone_start"]
        )

        if (
            bricks_count <= self.config.precision_priority_threshold
            and self.targeting_system.brick_coordinates
        ):
            if self.separation_zone_tracker.target_position_set:
                target_pos = self.separation_zone_tracker.target_position
                if target_pos is not None:
                    return int(target_pos)

            optimal_position = self._force_target_brick_from_coordinates(
                landing_x
            )
            if optimal_position is not None:
                safe_margin = 30
                paddle_half_width = self.paddle_width / 2
                from ..config import PaddleConfig

                boundary_offset = (
                    self.config.paddle.boundary_offset
                    if hasattr(self, "config")
                    else PaddleConfig.boundary_offset
                )
                min_position = paddle_half_width + boundary_offset
                max_position = (
                    self.screen_width - paddle_half_width - boundary_offset
                )
                optimal_position = max(
                    min_position, min(max_position, optimal_position)
                )

                # КРИТИЧНО: Применяем защиту от попадания в углы платформы
                optimal_position = self._ensure_safe_paddle_position(
                    float(optimal_position), landing_x
                )
                optimal_position = max(
                    min_position, min(max_position, int(optimal_position))
                )

                if in_separation_zone:
                    self._set_target_position_if_needed(
                        int(optimal_position), "brick_coords"
                    )

                if self.current_game_state:
                    self._log_paddle_movement(
                        self.current_game_state.paddle_position.x,
                        int(optimal_position),
                        f"Прицеливание по координатам (осталось {bricks_count} блоков)",
                        0.7,
                    )
                return int(optimal_position)

        if (
            in_separation_zone
            and self.separation_zone_tracker.target_position_set
        ):
            fixed_position = self.separation_zone_tracker.target_position
            if fixed_position is not None:
                return int(fixed_position)

        safe_margin = 30
        paddle_half_width = self.paddle_width / 2
        min_position = paddle_half_width + safe_margin
        from ..config import PaddleConfig

        boundary_offset = (
            self.config.paddle.boundary_offset
            if hasattr(self, "config")
            else PaddleConfig.boundary_offset
        )
        max_position = self.screen_width - paddle_half_width - boundary_offset
        base_position = max(min_position, min(max_position, int(landing_x)))

        # КРИТИЧНО: Применяем защиту от попадания в углы платформы
        base_position = self._ensure_safe_paddle_position(
            float(base_position), landing_x
        )
        base_position = max(
            min_position, min(max_position, int(base_position))
        )

        if in_separation_zone:
            self._set_target_position_if_needed(
                int(base_position), "простое движение"
            )

        if self.current_game_state is not None:
            self._log_paddle_movement(
                self.current_game_state.paddle_position.x,
                base_position,
                f"Простое движение к мячу (осталось {bricks_count} блоков)",
                0.5,
            )

        base_position_int = int(base_position)
        position_preference = (
            self.learning_system.get_optimal_position_preference(
                base_position_int
            )
        )
        if position_preference < 0.4:
            for offset in range(-40, 41, 10):
                test_x = base_position_int + offset
                if min_position <= test_x <= max_position:
                    pref = (
                        self.learning_system.get_optimal_position_preference(
                            test_x
                        )
                    )
                    if pref > 0.6:
                        return test_x
        return base_position_int

    def _set_target_position_if_needed(
        self, position: int, reason: str
    ) -> None:
        """
        Устанавливает целевую позицию, если она еще не установлена.

        ✅ ИСПРАВЛЕНО: Использует target_tracker для проверки максимального расстояния.
        """
        # ✅ ИСПРАВЛЕНО: Получаем текущую позицию платформы для проверки расстояния
        current_pos = None
        if self.current_game_state:
            current_pos = int(self.current_game_state.paddle_position.x)

        # ✅ ИСПРАВЛЕНО: Используем target_tracker для установки позиции с проверкой расстояния
        self.target_tracker.set_target_position(
            position, reason, self._logger, current_pos
        )
