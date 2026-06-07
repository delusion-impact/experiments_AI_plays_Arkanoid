"""
Final zone movement and emergency exit mixin for _handle_fixed_target.
"""

from typing import Dict, Optional, Tuple

from .paddle_constants import *
from .paddle_fixed_target_checks import PaddleFixedTargetChecksMixin
from .paddle_fixed_target_tracking import PaddleFixedTargetTrackingMixin


class PaddleFixedTargetFinalZoneMixin(
    PaddleFixedTargetChecksMixin,
    PaddleFixedTargetTrackingMixin,
):
    """Mixin for final zone processing and emergency exit."""

    def _execute_hysteresis_movement(
        self,
        current_x: int,
        ball_y: float,
        paddle_y: float,
        target_pos: int,
        distance_to_target: float,
        tolerance: int,
        target_frozen: bool,
    ) -> Optional[int]:
        def _finalize_and_return(movement_value: int) -> int:
            self._update_loop_tracking(
                movement_value, int(current_x), int(target_pos)
            )
            self._update_smoothness_tracking(movement_value, current_x)
            return movement_value

        hysteresis_threshold = tolerance * (
            HYSTERESIS_MULT
            if getattr(self, "_fixed_target_was_settled", False)
            else 1
        )

        if distance_to_target <= hysteresis_threshold:
            self._fixed_target_was_settled = True
            if ball_y >= paddle_y:
                self._logger.debug(
                    "[FIXED TARGET] Мяч достиг платформы, возвращаем 0"
                )
                return _finalize_and_return(0)

            saved_vx = self.target_tracker.get_saved_velocity()
            current_vel_x = (
                self.current_game_state.ball_velocity.x
                if self.current_game_state
                and hasattr(
                    self.current_game_state, "ball_velocity"
                )
                else 0
            )
            if (
                saved_vx is not None
                and current_vel_x is not None
                and not target_frozen
            ):
                vel_x_divergence = abs(current_vel_x - saved_vx)
                if vel_x_divergence > 1.0:
                    self._logger.warning(
                        f"[HYPOTHESIS #1] Платформа достигла цели, "
                        f"но траектория мяча изменилась! "
                        f"saved_vel_x={saved_vx:.1f} -> "
                        f"current_vel_x={current_vel_x:.1f} "
                        f"(divergence={vel_x_divergence:.1f}px). "
                        f"Сбрасываем цель для пересчёта."
                    )
                    self.separation_zone_tracker.last_reset_reason = (
                        "settled_trajectory_change"
                    )
                    self.target_tracker.reset_target_position(force=True)
                    self.target_tracker.update_saved_velocity(
                        current_vel_x
                    )
                    return None

            self._logger.debug(
                "[FIXED TARGET] Платформа близко к цели, возвращаем 0"
            )
            return _finalize_and_return(0)

        self._fixed_target_was_settled = False

        movement = (
            1
            if target_pos > current_x
            else (-1 if target_pos < current_x else 0)
        )
        if movement != 0:
            self._log_paddle_movement(
                current_x, target_pos, "moving_to_fixed_target", 1.0
            )
            self._logger.debug(
                f"[FIXED TARGET] Движение: {movement}, "
                f"distance={distance_to_target:.1f}px"
            )
            return _finalize_and_return(movement)

        self._logger.debug(
            "[FIXED TARGET] Цель совпадает с позицией, возвращаем 0"
        )
        return _finalize_and_return(0)

    def _process_final_zone_movement(
        self,
        current_x: int,
        paddle_speed: int,
        ball_y: float,
        ball_vel_y: float,
        zones: Dict[str, float],
        paddle_y: float,
        in_separation_zone: bool,
        target_frozen: bool,
    ) -> Optional[int]:
        current_target = self._update_final_zone_tracking(
            ball_y, ball_vel_y, paddle_y, current_x, in_separation_zone
        )
        if current_target is None:
            return None

        target_pos, distance_to_target, tolerance, _ = (
            self._stabilize_and_get_tolerance(
                current_x, paddle_speed, ball_y,
                ball_vel_y, paddle_y, current_target
            )
        )

        return self._execute_hysteresis_movement(
            current_x, ball_y, paddle_y, target_pos,
            distance_to_target, tolerance, target_frozen
        )

    def _process_emergency_exit(self, current_x: int) -> int:
        emergency_target = self.loop_prevention_system.get(
            "emergency_target_position"
        )

        if emergency_target is not None:
            hold_key = "emergency_hold_frames"
            hold_frames = self.loop_prevention_system.get(hold_key, 120)

            if not getattr(self, "_emergency_log_guard", False):
                exit_count = self.loop_prevention_system.get(
                    "emergency_exit_count", 0
                )
                self._logger.critical(
                    f"[EMERGENCY LOOP EXIT] "
                    f"ПРИНУДИТЕЛЬНЫЙ ПРОМАХ #{exit_count}: "
                    f"{emergency_target}px, hold={hold_frames} frames"
                )
                self._emergency_log_guard = True

            corrected_target = self._clamp_paddle_position(
                int(emergency_target)
            )
            self.target_tracker.set_target_position(
                corrected_target,
                "emergency_loop_exit",
                self._logger,
                current_x,
            )
            target_pos = int(corrected_target)
            movement = (
                1
                if target_pos > current_x
                else (-1 if target_pos < current_x else 0)
            )
            if movement != 0:
                self._update_loop_tracking(
                    movement, int(current_x), int(target_pos)
                )
                self._update_smoothness_tracking(movement, current_x)
                return movement

            hold_frames -= 1
            self.loop_prevention_system[hold_key] = hold_frames

            ball_passed = False
            if self.current_game_state:
                ball_y = self.current_game_state.ball_position.y
                paddle_y = self.current_game_state.paddle_position.y
                ball_passed = ball_y > paddle_y

            if hold_frames <= 0 or ball_passed:
                self.loop_prevention_system["emergency_loop_exit"] = False
                self.loop_prevention_system[
                    "emergency_target_position"
                ] = None
                self._emergency_log_guard = False
                self.loop_prevention_system.pop(hold_key, None)
                exit_count = (
                    self.loop_prevention_system.get(
                        "emergency_exit_count", 0
                    )
                    + 1
                )
                self.loop_prevention_system["emergency_exit_count"] = (
                    exit_count
                )
                next_hold = min(120 + exit_count * 60, 300)
                self.loop_prevention_system[hold_key] = next_hold
                if hasattr(self, "_logger"):
                    _reason = (
                        'Мяч пролетел мимо' if ball_passed
                        else 'Таймаут hold_frames'
                    )
                    self._logger.critical(
                        f"[EMERGENCY LOOP EXIT] Завершён #{exit_count}. "
                        f"{_reason}. "
                        f"Следующий hold={next_hold} frames"
                    )

            return 0

        self.loop_prevention_system["emergency_loop_exit"] = False
        self.loop_prevention_system["emergency_target_position"] = None
        self._emergency_log_guard = False
        return 0
