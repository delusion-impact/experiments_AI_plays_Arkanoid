"""
Обработчики fallback-стратегий выхода из зацикливания.
"""

from typing import Optional

from .ai_player_protocol import AIPlayerProtocol


class AIPlayerLoopHandlersFallbackMixin(AIPlayerProtocol):
    """Миксин fallback-обработчиков выхода из зацикливания."""

    def _apply_alternative_strategy(self, optimal_position: int) -> int:
        strategy_index = \
            self.loop_prevention_system["current_strategy_index"]
        strategy = self.loop_prevention_system["alternative_strategies"][
            strategy_index
        ]
        screen_center = self.screen_width // 2

        if strategy == "center_focus":
            return screen_center

        if strategy == "edge_focus":
            current_pos = getattr(
                self.current_game_state, "paddle_position", None
            )
            if current_pos and hasattr(current_pos, "x"):
                return (
                    self.screen_width - 70
                    if current_pos.x < screen_center
                    else 70
                )
            return 70

        if strategy == "predictive_targeting":
            target_brick = self._find_most_distant_brick()
            if target_brick:
                landing_x = self._predict_exact_landing_position()
                brick_center_x = (
                    getattr(target_brick, "x", 0)
                    + getattr(target_brick, "width", 60) / 2
                )
                offset_direction = 1 if brick_center_x > landing_x else -1
                return int(optimal_position + offset_direction * 30)

        return optimal_position

    def _find_most_distant_brick(self) -> Optional[object]:
        if (
            not self.current_game_state
            or not self.current_game_state.remaining_bricks
        ):
            return None

        bricks = self.current_game_state.remaining_bricks
        paddle_y = self.current_game_state.paddle_position.y

        most_distant_brick = None
        max_distance = -1.0

        for brick in bricks:
            brick_y = getattr(brick, "y", 0)
            distance = abs(paddle_y - brick_y)
            if distance > max_distance:
                max_distance = distance
                most_distant_brick = brick

        return most_distant_brick

    def _calculate_edge_hit_target(self) -> Optional[int]:
        if not self.current_game_state:
            return None
        if not hasattr(self, "trajectory_predictor"):
            return None

        try:
            intersection = (
                self.trajectory_predictor.predict_paddle_intersection(
                    self.current_game_state,
                    self.current_game_state.paddle_position.y,
                )
            )
            if intersection is None:
                return None

            landing_x = intersection.x
            ball_vx = self.current_game_state.ball_velocity.x
            paddle_width = getattr(self, "paddle_width", 100)

            paddle_half = paddle_width // 2
            offset_px = int(paddle_half * 0.88)

            if ball_vx >= 0:
                target = int(landing_x) - offset_px
            else:
                target = int(landing_x) + offset_px

            screen_width = getattr(self, "screen_width", 800)
            target = max(
                self.paddle_width // 2,
                min(screen_width - self.paddle_width // 2, target),
            )

            current_paddle = self.current_game_state.paddle_position.x
            wall_proximity = 150
            if (
                current_paddle < wall_proximity
                or current_paddle > screen_width - wall_proximity
            ):
                center = screen_width // 2
                self._logger.info(
                    f"[EDGE HIT #19] Платформа у стены ({current_paddle:.0f}), "
                    f"перенаправляем в центр {center}"
                )
                target = center

            if hasattr(self, "_logger"):
                self._logger.info(
                    f"[EDGE HIT #19] landing_x={landing_x:.0f} ball_vx={ball_vx:.1f} "
                    f"offset={offset_px}px target={target}px"
                )
            return target

        except Exception as e:
            if hasattr(self, "_logger"):
                self._logger.debug(f"[EDGE HIT #19] Ошибка расчёта: {e}")
            return None
