"""
_set_new_target mixin extracted from PaddleMovementAdaptiveMixin.
"""

from typing import Dict, Optional

from .paddle_constants import (
    DEFAULT_BALL_RADIUS,
    FINAL_INTERCEPT_DISTANCE_PX,
    TARGET_QUANTUM,
    TARGET_STABILITY_THRESHOLD,
)
from .paddle_target_setter_helpers import PaddleTargetSetterHelpersMixin


class PaddleTargetSetterMixin(PaddleTargetSetterHelpersMixin):
    """Mixin for _set_new_target logic."""

    def _set_new_target(
        self,
        current_x: int,
        paddle_speed: int,
        ball_y: float,
        ball_vel_y: float,
        zones: Dict[str, float],
    ) -> Optional[int]:
        separation_zone_start = zones["separation_zone_start"]
        paddle_zone_start = zones["paddle_zone_start"]
        in_separation_zone = (
            separation_zone_start <= ball_y < paddle_zone_start
            and ball_vel_y > 0
        )

        ball_speed = abs(ball_vel_y) if ball_vel_y > 0 else 0
        early_zone_start = self._get_adaptive_early_zone_start(
            ball_speed, separation_zone_start
        )
        in_early_zone = (
            early_zone_start <= ball_y < separation_zone_start
            and ball_vel_y > 0
        )
        in_target_zone = in_separation_zone or in_early_zone

        if not in_target_zone:
            return None

        if ball_vel_y <= 0:
            return None

        if not self.current_game_state:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        in_final_intercept_zone = (
            ball_vel_y > 0
            and 0 <= distance_to_paddle_y <= FINAL_INTERCEPT_DISTANCE_PX
        )
        if ball_y >= paddle_y:
            return None

        if self.target_tracker.is_target_set():
            if not self.current_game_state:
                return None

            ball_x = self.current_game_state.ball_position.x
            current_vel_x = (
                self.current_game_state.ball_velocity.x
                if hasattr(self.current_game_state, "ball_velocity")
                else 0
            )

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

            last_vel_y = self.separation_zone_tracker.last_ball_vel_y
            if last_vel_y is not None and last_vel_y <= 0 and ball_vel_y > 0:
                self._logger.debug(
                    "[NEW TARGET] Мяч сменил направление, сбрасываем старую цель и устанавливаем новую"
                )
                self.target_tracker.reset_target_position()
            elif last_vel_y is not None and last_vel_y > 0 and ball_vel_y < 0:
                self._logger.debug(
                    f"[NEW TARGET] Мяч отскочил от кирпича! vel_y изменился с {last_vel_y:.1f} (вниз) на {ball_vel_y:.1f} (вверх), "
                    f"сбрасываем цель и пересчитываем"
                )
                self.target_tracker.reset_target_position()
            elif brick_bounce_detected_here:
                self._logger.debug(
                    "[NEW TARGET] Обнаружен отскок от блока в зоне разделения! "
                    "Сбрасываем цель и пересчитываем"
                )
                self.target_tracker.reset_target_position()
            else:
                if in_separation_zone:
                    if in_final_intercept_zone:
                        if self.current_game_state and hasattr(
                            self.current_game_state, "ball_velocity"
                        ):
                            current_vel_x = (
                                self.current_game_state.ball_velocity.x
                            )
                            saved_vel_x = (
                                self.target_tracker.get_saved_velocity()
                            )
                            if (
                                saved_vel_x is not None
                                and abs(current_vel_x - saved_vel_x) > 1.0
                            ):
                                self._logger.debug(
                                    f"[OSCILLATION FIX][FINAL ZONE] vel_x изменилась "
                                    f"({saved_vel_x:.1f} -> {current_vel_x:.1f}), "
                                    f"сбрасываем цель"
                                )
                                self.target_tracker.reset_target_position()
                            elif saved_vel_x is not None:
                                # Force recalc for few bricks even in final zone
                                bricks_remaining = (
                                    len(
                                        self.current_game_state.remaining_bricks
                                    )
                                    if self.current_game_state
                                    else 999
                                )
                                precision_threshold = getattr(
                                    self.config,
                                    "precision_priority_threshold",
                                    10,
                                )
                                if bricks_remaining <= precision_threshold:
                                    self._logger.debug(
                                        f"[NEW TARGET][FINAL ZONE] "
                                        f"Мало блоков ({bricks_remaining}) — "
                                        f"пересчитываем цель в финальной зоне"
                                    )
                                    self.target_tracker.reset_target_position()
                                else:
                                    self._logger.debug(
                                        f"[OSCILLATION FIX][FINAL ZONE] "
                                        f"vel_x стабильна "
                                        f"({saved_vel_x:.1f} -> "
                                        f"{current_vel_x:.1f}), "
                                        f"НЕ сбрасываем цель"
                                    )
                        else:
                            self.target_tracker.reset_target_position()
                    elif self.current_game_state:
                        current_vel_x = (
                            self.current_game_state.ball_velocity.x
                            if hasattr(
                                self.current_game_state, "ball_velocity"
                            )
                            else 0
                        )
                        saved_vel_x = self.target_tracker.get_saved_velocity()
                        if (
                            saved_vel_x is not None
                            and abs(current_vel_x - saved_vel_x) > 0.5
                        ):
                            self._logger.debug(
                                f"[NEW TARGET] Траектория изменилась (vel_x: {saved_vel_x:.1f} -> {current_vel_x:.1f}), "
                                f"пересчитываем цель"
                            )
                            self.target_tracker.reset_target_position()
                        else:
                            bricks_remaining = (
                                len(self.current_game_state.remaining_bricks)
                                if self.current_game_state
                                else 999
                            )
                            precision_threshold = getattr(
                                self.config, "precision_priority_threshold", 10
                            )
                            if bricks_remaining <= precision_threshold:
                                self._logger.debug(
                                    f"[NEW TARGET] Мало блоков ({bricks_remaining}) — "
                                    f"принудительно пересчитываем цель на каждом цикле"
                                )
                                self.target_tracker.reset_target_position()
                            else:
                                return None
                else:
                    return None

        if not self.current_game_state:
            return None

        emergency_loop_exit = self.loop_prevention_system.get(
            "emergency_loop_exit", False
        )
        emergency_enabled = True
        if hasattr(self, "_get_setting"):
            emergency_enabled = self._get_setting(
                "emergency_loop_exit_enabled"
            )
        if emergency_loop_exit and emergency_enabled:
            return self._process_emergency_exit(current_x)

        paddle_y = self.current_game_state.paddle_position.y
        ball_lost = ball_y > paddle_y

        if ball_lost:
            return None

        optimal_x = self.get_optimal_paddle_position()

        if optimal_x is None:
            return self._fallback_movement(current_x, paddle_speed)

        if abs(optimal_x - current_x) < 1.0:
            if self.current_game_state:
                intersection_point = (
                    self.trajectory_predictor.predict_paddle_intersection(
                        self.current_game_state,
                        self.current_game_state.paddle_position.y,
                    )
                )

                if intersection_point is None:
                    landing_x = self._predict_exact_landing_position()
                else:
                    landing_x = intersection_point.x

                optimal_x = int(landing_x)

                self._logger.debug(
                    f"[NEW TARGET] get_optimal_paddle_position вернул текущую позицию ({current_x}), "
                    f"вычисляем предсказанную позицию приземления: {optimal_x}"
                )

        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        if (
            self.current_game_state
            and time_to_paddle != float("inf")
            and time_to_paddle > 0
        ):
            ball_x = self.current_game_state.ball_position.x
            ball_radius = getattr(self.config, "ball", None)
            ball_radius = (
                ball_radius.radius
                if ball_radius and hasattr(ball_radius, "radius")
                else DEFAULT_BALL_RADIUS
            )

            pass

        optimal_x = self._clamp_paddle_position(int(optimal_x))

        if TARGET_QUANTUM > 0:
            optimal_x = round(optimal_x / TARGET_QUANTUM) * TARGET_QUANTUM

        _last_target = getattr(self, "_last_anti_overshoot_target", None)
        if _last_target is not None:
            new_side = optimal_x - current_x
            old_side = _last_target - current_x
            same_side = (new_side >= 0) == (old_side >= 0)
            if not same_side and abs(new_side) > 100:
                intermediate = current_x + new_side // 2
                if self.current_game_state:
                    self._logger.debug(
                        f"[ANTI-OVERSHOOT] Смена направления target: "
                        f"{_last_target:.0f} → {optimal_x:.0f} "
                        f"(дист={abs(new_side):.0f}px). "
                        f"Промежуточная цель: {intermediate:.0f}"
                    )
                optimal_x = intermediate

        if self.target_tracker.is_target_set():
            current_target = self.target_tracker.get_target_position()
            if (
                current_target is not None
                and abs(current_target - optimal_x)
                < TARGET_STABILITY_THRESHOLD
            ):
                self._logger.debug(
                    f"[NEW TARGET] Траектория изменилась незначительно: "
                    f"текущая цель={current_target}, новая={optimal_x} (разница={abs(current_target - optimal_x)}px). "
                    f"Сохраняем текущую цель для стабильности."
                )
                optimal_x = current_target

        proximity_result = self._check_proximity_unreachable(
            optimal_x, current_x, distance_to_paddle_y, ball_vel_y
        )
        if proximity_result is not None:
            optimal_x = proximity_result

        movement, _ = self._apply_protected_source_override(
            optimal_x, current_x, ball_vel_y, paddle_speed
        )

        return self._calculate_final_movement(
            optimal_x, current_x, ball_y, paddle_y, time_to_paddle, movement
        )
