"""
Модуль для обработки зафиксированной целевой позиции платформы.
"""

from typing import Dict, Optional


class PaddleFixedTargetHandler:
    """Класс для обработки движения к зафиксированной цели."""

    def handle_fixed_target(
        self,
        current_x: int,
        paddle_speed: int,
        ball_y: float,
        ball_vel_y: float,
        zones: Dict[str, float],
    ) -> Optional[int]:
        """
        Обрабатывает движение к зафиксированной целевой позиции.

        Returns:
            Смещение платформы или None
        """
        if not self.target_tracker.is_target_set():
            return None

        if not self.current_game_state:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        ball_lost = ball_y > paddle_y

        if ball_lost:
            return None

        separation_zone_start = zones["separation_zone_start"]
        paddle_zone_start = zones["paddle_zone_start"]
        in_separation_zone = (
            separation_zone_start <= ball_y < paddle_zone_start
            and ball_vel_y > 0
        )

        if self._check_brick_bounce_and_reset(ball_vel_y, in_separation_zone):
            return None

        if self._check_direction_change_and_reset(
            ball_y, ball_vel_y, in_separation_zone
        ):
            return None

        self._update_ball_velocity_tracking(ball_y, ball_vel_y)

        if not in_separation_zone:
            if ball_y < separation_zone_start:
                return None

        current_target = self.target_tracker.get_target_position()
        if current_target is None:
            return None

        predicted_landing_x = self._get_predicted_landing_x()

        if self._should_protect_current_target():
            pass
        elif abs(current_target - predicted_landing_x) > 50:
            corrected_target = self._clamp_paddle_position(
                int(predicted_landing_x)
            )
            self.target_tracker.set_target_position(
                corrected_target, "direct_prediction", self._logger, current_x
            )
            current_target = corrected_target

        if self._check_wall_bounce_and_reset():
            return None

        if self._check_brick_bounce_immediate_and_reset(ball_y):
            return None

        target_pos = self._calculate_movement_to_target(
            current_x,
            current_target,
            ball_y,
            paddle_y,
            ball_vel_y,
            paddle_speed,
        )

        return target_pos

    def _check_brick_bounce_and_reset(
        self, ball_vel_y: float, in_separation_zone: bool
    ) -> bool:
        """Проверяет отскок от блока и сбрасывает цель."""
        brick_bounce_detected = self._detect_brick_bounce()

        if brick_bounce_detected:
            self._logger.debug(
                "[FIXED TARGET] [IMMEDIATE BOUNCE CHECK] "
                "Обнаружен отскок от блока при наличии зафиксированной цели!"
            )
            self.target_tracker.reset_target_position()
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            return True
        return False

    def _check_direction_change_and_reset(
        self, ball_y: float, ball_vel_y: float, in_separation_zone: bool
    ) -> bool:
        """Проверяет смену направления и сбрасывает цель."""
        last_vel_y = self.separation_zone_tracker.last_ball_vel_y

        if last_vel_y is not None and last_vel_y > 0 and ball_vel_y < 0:
            self._logger.debug(
                f"[FIXED TARGET] [EARLY BOUNCE DETECTION] Мяч отскочил от верхней границы!"
            )
            self.target_tracker.reset_target_position()
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            self.separation_zone_tracker.ball_moving_downward_last_frame = (
                False
            )
            return True

        if (
            last_vel_y is not None
            and last_vel_y <= 0
            and ball_vel_y > 0
            and in_separation_zone
        ):
            self._logger.debug(f"[DIRECTION CHANGE] Мяч сменил направление")
            self.target_tracker.reset_target_position()
            self.separation_zone_tracker.ball_moving_downward_last_frame = True
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            return True

        return False

    def _update_ball_velocity_tracking(
        self, ball_y: float, ball_vel_y: float
    ) -> None:
        """Обновляет отслеживание скорости мяча."""
        self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
        if ball_vel_y > 0:
            self.separation_zone_tracker.ball_moving_downward_last_frame = True
        elif ball_vel_y <= 0:
            self.separation_zone_tracker.ball_moving_downward_last_frame = (
                False
            )

    def _get_predicted_landing_x(self) -> float:
        """Получает предсказанную позицию приземления."""
        if not self.current_game_state:
            return 0.0

        intersection_point = (
            self.trajectory_predictor.predict_paddle_intersection(
                self.current_game_state,
                self.current_game_state.paddle_position.y,
            )
        )

        if intersection_point is None:
            return self._predict_exact_landing_position()
        return intersection_point.x

    def _should_protect_current_target(self) -> bool:
        """Определяет, нужно ли защищать текущую цель."""
        current_source = (
            self.target_tracker.get_target_source()
            if hasattr(self.target_tracker, "get_target_source")
            else None
        )
        is_last_brick_target = current_source == "last_brick_precision"
        is_precision_target = current_source in (
            "last_brick_precision",
            "few_bricks",
            "precision",
        )
        return is_last_brick_target or is_precision_target

    def _check_wall_bounce_and_reset(self) -> bool:
        """Проверяет отскок от стены и сбрасывает цель."""
        if not self.current_game_state:
            return False

        current_vel_x = (
            self.current_game_state.ball_velocity.x
            if hasattr(self.current_game_state, "ball_velocity")
            else 0
        )

        if self.target_tracker.check_wall_bounce(current_vel_x):
            self.target_tracker.reset_target_position()
            self.target_tracker.update_saved_velocity(current_vel_x)
            return True

        brick_bounce_detected = self._detect_brick_bounce()
        if brick_bounce_detected:
            self.target_tracker.reset_target_position()
            self.target_tracker.update_saved_velocity(current_vel_x)
            return True

        return False

    def _check_brick_bounce_immediate_and_reset(self, ball_y: float) -> bool:
        """Немедленная проверка отскока от блока."""
        return False

    def _calculate_movement_to_target(
        self,
        current_x: int,
        current_target: float,
        ball_y: float,
        paddle_y: float,
        ball_vel_y: float,
        paddle_speed: int,
    ) -> Optional[int]:
        """Рассчитывает движение к цели."""
        target_pos = int(current_target)

        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        if (
            time_to_paddle != float("inf")
            and time_to_paddle > 0
            and distance_to_paddle_y < 15
            and self.current_game_state
        ):
            new_optimal_x = self.get_optimal_paddle_position()
            if new_optimal_x is not None:
                new_target_pos = int(new_optimal_x)
                new_target_pos = self._clamp_paddle_position(new_target_pos)
                target_pos = new_target_pos
                self.target_tracker.set_target_position(
                    target_pos, "dynamic_correction", self._logger, current_x
                )

        target_pos = self._clamp_paddle_position(target_pos)

        distance_to_target = abs(current_x - target_pos)
        is_critical = self._is_critical_situation(
            distance_to_paddle_y, target_pos
        )

        tolerance = self._get_adaptive_tolerance(
            ball_vel_y, distance_to_target, paddle_speed, is_critical
        )

        buffer_zone = self._calculate_buffer_zone(
            ball_vel_y, is_critical, paddle_speed
        )

        if distance_to_target > tolerance + buffer_zone:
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
                self._log_paddle_movement(
                    current_x, target_pos, "moving_to_fixed_target", 1.0
                )
            return movement
        elif distance_to_target <= tolerance:
            if ball_y >= paddle_y:
                return 0

            if time_to_paddle < 3 and time_to_paddle > 0:
                movement = (
                    1
                    if target_pos > current_x
                    else (-1 if target_pos < current_x else 0)
                )
                return movement
            return 0
        else:
            if time_to_paddle < 5 and time_to_paddle > 0:
                movement = (
                    1
                    if target_pos > current_x
                    else (-1 if target_pos < current_x else 0)
                )
                return movement
            return 0

    def _is_critical_situation(
        self, distance_to_paddle: float, target_pos: int
    ) -> bool:
        """Определяет критическую ситуацию."""
        return (
            distance_to_paddle < 50
            or target_pos < 100
            or target_pos > self.screen_width - 100
        )

    def _calculate_buffer_zone(
        self, ball_vel_y: float, is_critical: bool, paddle_speed: int
    ) -> float:
        """Рассчитывает буферную зону."""
        if is_critical:
            return 0

        ball_speed = abs(ball_vel_y) if ball_vel_y > 0 else 0

        if ball_speed >= 28:
            return paddle_speed * 0.12
        elif ball_speed >= 25:
            return paddle_speed * 0.10
        elif ball_speed >= 20:
            return paddle_speed * 0.08
        else:
            return paddle_speed * 0.15
