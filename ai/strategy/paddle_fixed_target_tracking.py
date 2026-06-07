"""
Final-zone tracking and stabilize helpers for _handle_fixed_target.
"""

from typing import Optional, Tuple

from .paddle_constants import *


class PaddleFixedTargetTrackingMixin:
    """Mixin for final-zone tracking and tolerance stabilization."""

    def _update_final_zone_tracking(
        self,
        ball_y: float,
        ball_vel_y: float,
        paddle_y: float,
        current_x: int,
        in_separation_zone: bool,
    ) -> Optional[int]:
        self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
        if ball_vel_y > 0:
            self.separation_zone_tracker.ball_moving_downward_last_frame = (
                True
            )
        elif ball_vel_y <= 0:
            self.separation_zone_tracker.ball_moving_downward_last_frame = (
                False
            )

        current_target = self.target_tracker.get_target_position()

        target_set_status = self.target_tracker.is_target_set()
        self._logger.debug(
            f"[DEBUG FINAL ZONE] Вход в _handle_fixed_target: "
            f"target_set={target_set_status}, "
            f"current_target={current_target}"
        )

        if current_target is None:
            self._logger.debug(
                "[FIXED TARGET] Цель не установлена — "
                "возвращаем None для _set_new_target"
            )
            return None

        distance_to_paddle_y = (
            paddle_y - ball_y if ball_y < paddle_y else 0
        )
        in_final_intercept_zone = (
            ball_vel_y > 0
            and 0 <= distance_to_paddle_y <= FINAL_INTERCEPT_DISTANCE_PX
        )

        if in_separation_zone or in_final_intercept_zone:
            import time as _t

            _now = _t.time()
            _last_log = getattr(self, "_paddle_diag_last_log", 0.0)
            if _now - _last_log >= 0.2:
                self._paddle_diag_last_log = _now
                current_vel_x_for_log = (
                    self.current_game_state.ball_velocity.x
                    if self.current_game_state
                    else 0
                )
                _paddle_x = current_x
                _target = current_target
                _dist = abs(_target - _paddle_x)
                _dir = (
                    'L' if _target < _paddle_x
                    else 'R' if _target > _paddle_x
                    else '='
                )
                self._logger.info(
                    f"[PADDLE DIAG] ball_y={ball_y:.0f} "
                    f"ball_vx={current_vel_x_for_log:.1f} "
                    f"paddle_x={_paddle_x} target={_target} "
                    f"dist={_dist} dir={_dir}"
                )

        if self.current_game_state:
            _vel_x = (
                self.current_game_state.ball_velocity.x
                if hasattr(self.current_game_state, "ball_velocity")
                else 0
            )
            self.target_tracker.update_saved_velocity(_vel_x)

        return current_target

    def _stabilize_and_get_tolerance(
        self,
        current_x: int,
        paddle_speed: int,
        ball_y: float,
        ball_vel_y: float,
        paddle_y: float,
        current_target: float,
    ) -> Tuple[int, float, int, float]:
        target_pos = int(current_target)

        if hasattr(self, "_prev_fixed_target"):
            prev = self._prev_fixed_target
            if (
                abs(target_pos - prev) < TARGET_STABILITY_THRESHOLD
                and abs(current_x - prev) < TARGET_STABILITY_THRESHOLD * 3
            ):
                target_pos = prev
        self._prev_fixed_target = target_pos

        distance_to_paddle_y = (
            paddle_y - ball_y if ball_y < paddle_y else 0
        )
        _time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        target_pos = self._clamp_paddle_position(target_pos)

        distance_to_target = abs(current_x - target_pos)

        distance_to_paddle_y = (
            paddle_y - ball_y if ball_y < paddle_y else 0
        )
        is_critical = (
            distance_to_paddle_y < 50
            or target_pos < 100
            or target_pos > self.screen_width - 100
        )

        tolerance = self._get_adaptive_tolerance(
            ball_vel_y,
            distance_to_target,
            paddle_speed,
            is_critical,
        )

        self._logger.debug(
            f"[FIXED TARGET] current_x={current_x:.1f}, "
            f"target_pos={target_pos:.1f}, "
            f"distance={distance_to_target:.1f}px, "
            f"tolerance={tolerance}"
        )

        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        return target_pos, distance_to_target, tolerance, time_to_paddle
