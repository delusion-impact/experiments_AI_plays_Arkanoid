"""
Helper mixin for paddle target setter logic.
"""

import pygame

from .paddle_constants import (
    DEFAULT_BALL_RADIUS,
    FINAL_INTERCEPT_DISTANCE_PX,
    MIN_RESET_INTERVAL,
    PROTECTED_SOURCE_MAX_DIFF,
    TARGET_QUANTUM,
    TARGET_STABILITY_THRESHOLD,
)


class PaddleTargetSetterHelpersMixin:
    def _check_proximity_unreachable(
        self, optimal_x, current_x, distance_to_paddle_y, ball_vel_y
    ):
        if (
            distance_to_paddle_y > 0
            and ball_vel_y > 0
            and self.target_tracker.is_target_set()
        ):
            current_target = self.target_tracker.get_target_position()
            if current_target is not None:
                current_paddle_speed = getattr(
                    self.config.paddle, "speed", 60
                )
                time_to_paddle_new = distance_to_paddle_y / ball_vel_y
                distance_to_new_target = abs(optimal_x - current_x)
                frames_needed = (
                    distance_to_new_target / current_paddle_speed
                    if current_paddle_speed > 0
                    else 999
                )
                if (
                    time_to_paddle_new > 0
                    and frames_needed > time_to_paddle_new * 1.5
                ):
                    self._logger.debug(
                        f"[NEW TARGET] Мяч слишком близко "
                        f"(time_to_paddle={time_to_paddle_new:.1f}), "
                        f"НОВЫЙ target={optimal_x} НЕ ДОСТИЖИМ "
                        f"(нужно {frames_needed:.1f} кадров). "
                        f"Сохраняем текущую цель={current_target}."
                    )
                    return current_target
        return None

    def _apply_protected_source_override(
        self, optimal_x, current_x, ball_vel_y, paddle_speed
    ):
        current_source = None
        if hasattr(self.target_tracker, "get_target_source"):
            current_source = self.target_tracker.get_target_source()

        protected_sources = (
            "last_brick_precision",
            "few_bricks",
            "precision",
            "final_brick",
        )
        is_protected = current_source in protected_sources

        use_original_source = False
        if is_protected:
            current_target = self.target_tracker.get_target_position()
            if current_target is not None:
                if (
                    abs(current_target - optimal_x)
                    < PROTECTED_SOURCE_MAX_DIFF
                ):
                    self._logger.debug(
                        f"[NEW TARGET] Защита от зацикливания: "
                        f"сохраняем {current_source} позицию "
                        f"{current_target:.1f} "
                        f"(новая={optimal_x:.1f}, "
                        f"разница={abs(current_target - optimal_x):.1f}px "
                        f"< 80px)"
                    )
                    optimal_x = current_target
                    use_original_source = True
                else:
                    reset_interval = getattr(
                        self.separation_zone_tracker,
                        "MIN_RESET_INTERVAL",
                        MIN_RESET_INTERVAL,
                    )
                    frames_since = 0
                    reset_reason = getattr(
                        self.separation_zone_tracker,
                        "last_reset_reason",
                        None,
                    )

                    if reset_reason == "wall_proximity":
                        self._logger.debug(
                            "[NEW TARGET] Разрешён перезапись цели "
                            "после сброса у стенки, сбрасываем защиту"
                        )
                    else:
                        if hasattr(
                            self.separation_zone_tracker,
                            "target_reset_frame"
                        ):
                            try:
                                frames_since = (
                                    pygame.time.get_ticks()
                                    - self.separation_zone_tracker.target_reset_frame
                                )
                            except Exception:
                                pass

                        if frames_since < reset_interval:
                            self._logger.debug(
                                f"[NEW TARGET] Защита от зацикливания: "
                                f"игнорируем новую позицию "
                                f"{optimal_x:.1f}, "
                                f"сохраняем "
                                f"{current_source}={current_target:.1f} "
                                f"(сброс был {frames_since}ms назад)"
                            )
                            optimal_x = current_target
                            use_original_source = True

        source_to_use = (
            current_source if use_original_source else "new_target"
        )

        optimal_x = self._clamp_paddle_position(int(optimal_x))
        self._last_anti_overshoot_target = optimal_x

        self.target_tracker.set_target_position(
            optimal_x, source_to_use, self._logger, current_x
        )

        distance = optimal_x - current_x
        tolerance = self._get_adaptive_tolerance(
            ball_vel_y, abs(distance), paddle_speed, False
        )

        deadband = 2
        if abs(distance) <= deadband:
            return 0, distance

        return 1 if distance > 0 else -1, distance

    def _calculate_final_movement(
        self, optimal_x, current_x, ball_y, paddle_y,
        time_to_paddle, movement
    ):
        distance = optimal_x - current_x
        if ball_y >= paddle_y or (
            time_to_paddle < 0.3
            and time_to_paddle > 0
            and abs(distance) <= 2
        ):
            return 0

        self._logger.debug(
            f"[NEW TARGET] Движение: {movement}, "
            f"current={current_x:.1f}, "
            f"target={optimal_x:.1f}, "
            f"distance={abs(distance):.1f}px, "
            f"time_to_paddle={time_to_paddle:.1f}"
        )
        return movement
