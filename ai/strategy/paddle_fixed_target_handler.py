"""
_handle_fixed_target orchestrator mixin.

Inherits from PaddleFixedTargetFinalZoneMixin for all decomposed logic.
"""

from typing import Dict, Optional

from .paddle_constants import *
from .paddle_fixed_target_final_zone import PaddleFixedTargetFinalZoneMixin


class PaddleFixedTargetHandlerMixin(PaddleFixedTargetFinalZoneMixin):
    """Orchestrator mixin for _handle_fixed_target."""

    def _detect_trajectory_change(
        self, current_vel_x: float, target_frozen: bool
    ) -> Optional[int]:
        prev_saved_vel_x = self.target_tracker.get_saved_velocity()
        vel_x_changed = (
            prev_saved_vel_x is not None
            and isinstance(prev_saved_vel_x, (int, float))
            and abs(current_vel_x - prev_saved_vel_x) > 1.0
        )
        if vel_x_changed and not target_frozen:
            if (
                self.loop_prevention_system.get("edge_hit_target")
                is not None
            ):
                self.loop_prevention_system["edge_hit_target"] = None
                self._logger.debug(
                    f"[EDGE HIT #19] Сброшен edge_hit_target после bounce. "
                    f"vel_x {prev_saved_vel_x:.1f} -> {current_vel_x:.1f}"
                )
            self._logger.debug(
                f"[FIXED TARGET] Траектория изменилась: "
                f"vel_x {prev_saved_vel_x:.1f} -> {current_vel_x:.1f}, "
                f"сбрасываем цель для пересчета"
            )
            self.target_tracker.update_saved_velocity(current_vel_x)
            return None
        return None

    def _detect_inline_brick_bounce(
        self,
        current_vel_x: float,
        ball_x: float,
        ball_y: float,
        ball_vel_y: float,
        target_frozen: bool,
    ) -> Optional[int]:
        brick_bounce_detected_here = False
        if (
            self._last_ball_position is not None
            and self._last_ball_velocity is not None
        ):
            last_vel_y = self._last_ball_velocity.y
            vel_y_direction_change = last_vel_y > 0 and ball_vel_y < 0
            position_change = abs(ball_x - self._last_ball_position.x)
            y_change = ball_y - self._last_ball_position.y
            vel_y_change = abs(ball_vel_y - last_vel_y)

            if ball_y > 30:
                if (
                    vel_y_direction_change
                    or (position_change > 15 and y_change < -3)
                    or (vel_y_change > 5 and y_change < -3)
                ):
                    vel_x_change = abs(
                        current_vel_x - self._last_ball_velocity.x
                    )
                    if vel_x_change < 15 or vel_y_direction_change:
                        brick_bounce_detected_here = True
                        self._logger.debug(
                            "[FIXED TARGET] Обнаружен отскок от блока! "
                            "Сбрасываем зафиксированную цель"
                        )

        if not target_frozen and self.target_tracker.check_wall_bounce(
            current_vel_x
        ):
            self.separation_zone_tracker.last_reset_reason = "wall_bounce"
            self.target_tracker.reset_target_position(force=True)
            self.target_tracker.update_saved_velocity(current_vel_x)
            return None
        elif not target_frozen and brick_bounce_detected_here:
            self.target_tracker.update_saved_velocity(current_vel_x)
            return None

        return None

    def _detect_early_bounce(
        self,
        ball_vel_y: float,
        in_separation_zone: bool,
        target_frozen: bool,
    ) -> Optional[int]:
        if not target_frozen and self.target_tracker.is_target_set():
            brick_bounce_detected_immediate = self._detect_brick_bounce()

            if brick_bounce_detected_immediate:
                self._logger.debug(
                    "[FIXED TARGET] [IMMEDIATE BOUNCE CHECK] "
                    "Обнаружен отскок от блока при наличии "
                    "зафиксированной цели!"
                )
                self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
                return None

        last_vel_y = self.separation_zone_tracker.last_ball_vel_y
        if (
            not target_frozen
            and last_vel_y is not None
            and last_vel_y > 0
            and ball_vel_y < 0
        ):
            self._logger.debug(
                "[FIXED TARGET] [EARLY BOUNCE DETECTION] "
                "Мяч отскочил от верхней границы! "
                f"vel_y изменился с {last_vel_y:.1f} (вниз) "
                f"на {ball_vel_y:.1f} (вверх)"
            )
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            self.separation_zone_tracker.ball_moving_downward_last_frame = (
                False
            )
            return None

        if (
            last_vel_y is not None
            and last_vel_y <= 0
            and ball_vel_y > 0
            and in_separation_zone
        ):
            self._logger.debug(
                "[DIRECTION CHANGE] Мяч сменил направление с вверх "
                f"(vel_y={last_vel_y:.1f}) "
                f"на вниз (vel_y={ball_vel_y:.1f})"
            )
            self.separation_zone_tracker.ball_moving_downward_last_frame = (
                True
            )
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            return None

        return None

    def _handle_fixed_target(
        self,
        current_x: int,
        paddle_speed: int,
        ball_y: float,
        ball_vel_y: float,
        zones: Dict[str, float],
    ) -> Optional[int]:
        result = self._process_edge_hit_target(current_x)
        if result is not None:
            return result

        self._update_cooldowns()
        anti_stuck_cd = self.loop_prevention_system.get(
            "_anti_stuck_cooldown", 0
        )

        result = self._check_emergency_exit_active(current_x, anti_stuck_cd)
        if result is not None:
            return result

        if self._handle_ball_lost_state(ball_y):
            return None

        paddle_y = self.current_game_state.paddle_position.y
        separation_zone_start = zones["separation_zone_start"]
        paddle_zone_start = zones["paddle_zone_start"]
        in_separation_zone = (
            separation_zone_start <= ball_y < paddle_zone_start
            and ball_vel_y > 0
        )

        paddle_y = self.current_game_state.paddle_position.y
        _d2p = paddle_y - ball_y if ball_y < paddle_y else 0
        _time_to_paddle_early = (
            _d2p / ball_vel_y if ball_vel_y > 0 and _d2p > 0
            else float("inf")
        )

        current_vel_x = (
            self.current_game_state.ball_velocity.x
            if hasattr(self.current_game_state, "ball_velocity")
            else 0
        )

        ball_x = self.current_game_state.ball_position.x
        ball_radius = getattr(self.config, "ball", None)
        ball_radius = (
            ball_radius.radius
            if ball_radius and hasattr(ball_radius, "radius")
            else DEFAULT_BALL_RADIUS
        )
        distance_to_paddle_y = (
            paddle_y - ball_y if ball_y < paddle_y else 0
        )
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        self._check_ball_past_target(
            current_vel_x, ball_x, distance_to_paddle_y, time_to_paddle
        )

        target_frozen = self._handle_target_freeze(time_to_paddle)

        if (
            time_to_paddle != float("inf")
            and time_to_paddle > 0
            and not target_frozen
        ):
            if current_vel_x > 0:
                if self._process_wall_check_right(
                    current_x, current_vel_x, ball_x,
                    ball_radius, time_to_paddle
                ):
                    return None
            elif current_vel_x < 0:
                if self._process_wall_check_left(
                    current_x, current_vel_x, ball_x,
                    ball_radius, time_to_paddle
                ):
                    return None

        result = self._detect_trajectory_change(
            current_vel_x, target_frozen
        )
        if result is not None:
            return result

        self.target_tracker.update_saved_velocity(current_vel_x)

        result = self._detect_inline_brick_bounce(
            current_vel_x, ball_x, ball_y, ball_vel_y, target_frozen
        )
        if result is not None:
            return result

        result = self._detect_early_bounce(
            ball_vel_y, in_separation_zone, target_frozen
        )
        if result is not None:
            return result

        return self._process_final_zone_movement(
            current_x, paddle_speed, ball_y, ball_vel_y, zones,
            paddle_y, in_separation_zone, target_frozen
        )
