"""
Adaptive / zone-based логика для движения платформы.

Содержит методы:
- _set_new_target - установка новой целевой позиции
- _handle_fixed_target - движение к зафиксированной цели
"""

from typing import Optional, Dict, Any


class PaddleMovementAdaptiveMixin:
    """
    Миксин для адаптивной логики:
    - _set_new_target
    - _handle_fixed_target
    - логика работы с ZoneHandler / TargetTracker
    """

    def _set_new_target(
        self,
        current_x: int,
        paddle_speed: int,
        ball_y: float,
        ball_vel_y: float,
        zones: Dict[str, float],
    ) -> Optional[int]:
        """
        Устанавливает новую целевую позицию.

        Args:
            current_x: Текущая X-координата платформы
            paddle_speed: Скорость движения платформы
            ball_y: Y-координата мяча
            ball_vel_y: Y-скорость мяча
            zones: Словарь с границами зон

        Returns:
            Смещение платформы или None, если цель не установлена
        """
        separation_zone_start = zones["separation_zone_start"]
        paddle_zone_start = zones["paddle_zone_start"]
        in_separation_zone = (
            separation_zone_start <= ball_y < paddle_zone_start and ball_vel_y > 0
        )

        # ✅ АДАПТИВНОЕ РАННЕЕ ПРЕДСКАЗАНИЕ: Разные пороги для разных скоростей
        ball_speed = abs(ball_vel_y) if ball_vel_y > 0 else 0
        early_zone_start = self._get_adaptive_early_zone_start(
            ball_speed, separation_zone_start
        )
        in_early_zone = (
            early_zone_start <= ball_y < separation_zone_start and ball_vel_y > 0
        )
        in_target_zone = in_separation_zone or in_early_zone

        if not in_target_zone:
            return None

        if ball_vel_y <= 0:
            return None

        if not self.current_game_state:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        if ball_y >= paddle_y:
            return None

        # КРИТИЧНО: В зоне разделения всегда пересчитываем цель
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
                        vel_x_change = abs(current_vel_x - self._last_ball_velocity.x)
                        if vel_x_change < 15 or vel_y_direction_change:
                            brick_bounce_detected_here = True

            last_vel_y = self.separation_zone_tracker.last_ball_vel_y
            if last_vel_y is not None and last_vel_y <= 0 and ball_vel_y > 0:
                self._logger.debug(
                    f"[NEW TARGET] Мяч сменил направление, сбрасываем старую цель и устанавливаем новую"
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
                    f"[NEW TARGET] Обнаружен отскок от блока в зоне разделения! "
                    f"Сбрасываем цель и пересчитываем"
                )
                self.target_tracker.reset_target_position()
            else:
                if in_separation_zone:
                    if self.current_game_state:
                        current_vel_x = (
                            self.current_game_state.ball_velocity.x
                            if hasattr(self.current_game_state, "ball_velocity")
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
                            return None
                else:
                    return None

        if not self.current_game_state:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        ball_lost = ball_y > paddle_y

        if ball_lost:
            return None

        # Устанавливаем целевую позицию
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
            ball_vel_x = (
                self.current_game_state.ball_velocity.x
                if hasattr(self.current_game_state, "ball_velocity")
                else 0
            )
            ball_radius = getattr(self.config, "ball", None)
            ball_radius = (
                ball_radius.radius
                if ball_radius and hasattr(ball_radius, "radius")
                else 8
            )

            if ball_vel_x > 0:
                distance_to_right_wall = self.screen_width - ball_radius - ball_x
                if distance_to_right_wall > 0:
                    time_to_right_wall = (
                        distance_to_right_wall / ball_vel_x
                        if ball_vel_x > 0
                        else float("inf")
                    )
                    if time_to_right_wall < time_to_paddle and time_to_right_wall > 0:
                        max_right_x = self.screen_width - self.paddle_width // 2
                        self._logger.debug(
                            f"[WALL BOUNCE DETECTION] Мяч летит к правой стене! "
                            f"time_to_wall={time_to_right_wall:.1f} < time_to_paddle={time_to_paddle:.1f}, "
                            f"устанавливаем максимальную правую позицию: {max_right_x:.1f}"
                        )
                        optimal_x = max_right_x

            elif ball_vel_x < 0:
                distance_to_left_wall = ball_x - ball_radius
                if distance_to_left_wall > 0:
                    time_to_left_wall = (
                        distance_to_left_wall / abs(ball_vel_x)
                        if ball_vel_x < 0
                        else float("inf")
                    )
                    if time_to_left_wall < time_to_paddle and time_to_left_wall > 0:
                        min_left_x = self.paddle_width // 2
                        self._logger.debug(
                            f"[WALL BOUNCE DETECTION] Мяч летит к левой стене! "
                            f"time_to_wall={time_to_left_wall:.1f} < time_to_paddle={time_to_paddle:.1f}, "
                            f"устанавливаем максимальную левую позицию: {min_left_x:.1f}"
                        )
                        optimal_x = min_left_x

        distance_to_target = abs(current_x - optimal_x)
        MAX_TARGET_DISTANCE = 250

        predicted_landing_x = None
        if self.current_game_state:
            intersection_point = self.trajectory_predictor.predict_paddle_intersection(
                self.current_game_state, self.current_game_state.paddle_position.y
            )

            if intersection_point is None:
                predicted_landing_x = self._predict_exact_landing_position()
            else:
                predicted_landing_x = intersection_point.x

        if (
            time_to_paddle != float("inf")
            and time_to_paddle > 0
            and distance_to_target > 0
        ):
            frames_available = max(1, int(time_to_paddle))
            max_reachable_distance = paddle_speed * frames_available

            if distance_to_target > max_reachable_distance * 1.5:
                if predicted_landing_x is not None:
                    optimal_x = int(predicted_landing_x)
                    self._logger.debug(
                        f"[NEW TARGET] Целевая позиция недостижима, корректируем до {optimal_x}"
                    )
                else:
                    optimal_x = current_x

        optimal_x = self._clamp_paddle_position(int(optimal_x))

        # КРИТИЧНО: Защита от зацикливания - если защищённый source, не перезаписываем его
        # Проверяем текущий источник позиции
        current_source = None
        if hasattr(self.target_tracker, "get_target_source"):
            current_source = self.target_tracker.get_target_source()

        # Защищённые источники - их нельзя перезаписывать без явной причины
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
                # Проверяем, если разница небольшая (менее 80px) - сохраняем старую позицию и source
                if abs(current_target - optimal_x) < 80:
                    self._logger.debug(
                        f"[NEW TARGET] Защита от зацикливания: сохраняем {current_source} позицию {current_target:.1f} "
                        f"(новая={optimal_x:.1f}, разница={abs(current_target - optimal_x):.1f}px < 80px)"
                    )
                    optimal_x = current_target
                    use_original_source = True
                else:
                    # Если разница большая - проверяем, был ли сброс недавно
                    reset_interval = getattr(
                        self.separation_zone_tracker, "MIN_RESET_INTERVAL", 150
                    )
                    frames_since = 0
                    if hasattr(self.separation_zone_tracker, "target_reset_frame"):
                        try:
                            import pygame

                            frames_since = (
                                pygame.time.get_ticks()
                                - self.separation_zone_tracker.target_reset_frame
                            )
                        except:
                            pass

                    if frames_since < reset_interval:
                        self._logger.debug(
                            f"[NEW TARGET] Защита от зацикливания: игнорируем новую позицию {optimal_x:.1f}, "
                            f"сохраняем {current_source}={current_target:.1f} (сброс был {frames_since}ms назад)"
                        )
                        optimal_x = current_target
                        use_original_source = True
                    # Если сброс был давно - разрешаем новую позицию и source

        # Используем либо original source, либо new_target
        source_to_use = current_source if use_original_source else "new_target"

        optimal_x = self._clamp_paddle_position(int(optimal_x))

        self.target_tracker.set_target_position(
            optimal_x, source_to_use, self._logger, current_x
        )

        distance = optimal_x - current_x
        tolerance = self._get_adaptive_tolerance(
            ball_vel_y, abs(distance), paddle_speed, False
        )

        if abs(distance) <= tolerance:
            return 0

        movement = 1 if distance > 0 else (-1 if distance < 0 else 0)
        return movement

    def _handle_fixed_target(
        self,
        current_x: int,
        paddle_speed: int,
        ball_y: float,
        ball_vel_y: float,
        zones: Dict[str, float],
    ) -> Optional[int]:
        """
        Обрабатывает движение к зафиксированной целевой позиции.

        Args:
            current_x: Текущая X-координата платформы
            paddle_speed: Скорость движения платформы
            ball_y: Y-координата мяча
            ball_vel_y: Y-скорость мяча
            zones: Словарь с границами зон

        Returns:
            Смещение платформы или None, если позиция не зафиксирована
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
            separation_zone_start <= ball_y < paddle_zone_start and ball_vel_y > 0
        )

        if self.target_tracker.is_target_set():
            brick_bounce_detected_immediate = self._detect_brick_bounce()

            if brick_bounce_detected_immediate:
                self._logger.debug(
                    "[FIXED TARGET] [IMMEDIATE BOUNCE CHECK] "
                    "Обнаружен отскок от блока при наличии зафиксированной цели! "
                    "Немедленно сбрасываем целевую позицию и возвращаемся для пересчета"
                )
                self.target_tracker.reset_target_position()
                self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
                return None

        last_vel_y = self.separation_zone_tracker.last_ball_vel_y
        if last_vel_y is not None and last_vel_y > 0 and ball_vel_y < 0:
            self._logger.debug(
                f"[FIXED TARGET] [EARLY BOUNCE DETECTION] Мяч отскочил от верхней границы! "
                f"vel_y изменился с {last_vel_y:.1f} (вниз) на {ball_vel_y:.1f} (вверх), "
                f"сбрасываем целевую позицию и немедленно пересчитываем"
            )
            self.target_tracker.reset_target_position()
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            self.separation_zone_tracker.ball_moving_downward_last_frame = False
            return None

        if (
            last_vel_y is not None
            and last_vel_y <= 0
            and ball_vel_y > 0
            and in_separation_zone
        ):
            self._logger.debug(
                f"[DIRECTION CHANGE] Мяч сменил направление с вверх (vel_y={last_vel_y:.1f}) "
                f"на вниз (vel_y={ball_vel_y:.1f}), сбрасываем целевую позицию"
            )
            self.target_tracker.reset_target_position()
            self.separation_zone_tracker.ball_moving_downward_last_frame = True
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            return None

        self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
        if ball_vel_y > 0:
            self.separation_zone_tracker.ball_moving_downward_last_frame = True
        elif ball_vel_y <= 0:
            self.separation_zone_tracker.ball_moving_downward_last_frame = False

        if not in_separation_zone:
            if ball_y < separation_zone_start:
                return None

        current_target = self.target_tracker.get_target_position()
        if current_target is None:
            return None

        if self.current_game_state:
            intersection_point = self.trajectory_predictor.predict_paddle_intersection(
                self.current_game_state, self.current_game_state.paddle_position.y
            )

            if intersection_point is None:
                predicted_landing_x = self._predict_exact_landing_position()
            else:
                predicted_landing_x = intersection_point.x

            # КРИТИЧНО: Не перезаписываем позицию для последнего кирпича (last_brick_precision)
            # Это предотвращает зацикливание между direct_prediction и last_brick_precision
            current_source = (
                self.target_tracker.get_target_source()
                if hasattr(self.target_tracker, "get_target_source")
                else None
            )
            is_last_brick_target = current_source == "last_brick_precision"

            # Также защищаем позиции few_bricks и precision от перезаписи
            is_precision_target = current_source in (
                "last_brick_precision",
                "few_bricks",
                "precision",
            )

            if abs(current_target - predicted_landing_x) > 50:
                if is_last_brick_target or is_precision_target:
                    self._logger.debug(
                        f"[FIXED TARGET] Защита от зацикливания: не перезаписываем {current_source} "
                        f"(разница {abs(current_target - predicted_landing_x):.1f}px)"
                    )
                    # Не перезаписываем - сохраняем текущую цель для последнего кирпича
                else:
                    self._logger.debug(
                        f"[FIXED TARGET] Целевая позиция ({current_target:.1f}px) не соответствует "
                        f"предсказанной позиции приземления ({predicted_landing_x:.1f}px, разница: {abs(current_target - predicted_landing_x):.1f}px), "
                        f"используем предсказанную позицию напрямую"
                    )
                    corrected_target = self._clamp_paddle_position(
                        int(predicted_landing_x)
                    )
                    self.target_tracker.set_target_position(
                        corrected_target, "direct_prediction", self._logger, current_x
                    )
                    current_target = corrected_target

        if self.current_game_state:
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
                ball_x = self.current_game_state.ball_position.x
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
                        vel_x_change = abs(current_vel_x - self._last_ball_velocity.x)
                        if vel_x_change < 15 or vel_y_direction_change:
                            brick_bounce_detected_here = True
                            self._logger.debug(
                                f"[FIXED TARGET] Обнаружен отскок от блока! Сбрасываем зафиксированную цель"
                            )

            if self.target_tracker.check_wall_bounce(current_vel_x):
                self.target_tracker.reset_target_position()
                self.target_tracker.update_saved_velocity(current_vel_x)
                return None
            elif brick_bounce_detected_here:
                self.target_tracker.reset_target_position()
                self.target_tracker.update_saved_velocity(current_vel_x)
                return None

            ball_x = self.current_game_state.ball_position.x
            ball_radius = getattr(self.config, "ball", None)
            ball_radius = (
                ball_radius.radius
                if ball_radius and hasattr(ball_radius, "radius")
                else 8
            )
            distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
            time_to_paddle = (
                distance_to_paddle_y / ball_vel_y
                if ball_vel_y > 0 and distance_to_paddle_y > 0
                else float("inf")
            )

            WALL_BOUNCE_THRESHOLD = 3

            if time_to_paddle != float("inf") and time_to_paddle > 0:
                if current_vel_x > 0:
                    distance_to_right_wall = self.screen_width - ball_radius - ball_x
                    if distance_to_right_wall > 0:
                        time_to_right_wall = (
                            distance_to_right_wall / current_vel_x
                            if current_vel_x > 0
                            else float("inf")
                        )
                        if (
                            0 < time_to_right_wall < WALL_BOUNCE_THRESHOLD
                            and time_to_right_wall < time_to_paddle
                        ):
                            self._logger.debug(
                                f"[FIXED TARGET WALL CHECK] Мяч очень близко к правой стене! "
                                f"time_to_wall={time_to_right_wall:.1f} < {WALL_BOUNCE_THRESHOLD}, "
                                f"сбрасываем цель для пересчета"
                            )
                            self.target_tracker.reset_target_position()
                            self.target_tracker.update_saved_velocity(current_vel_x)
                            return None

                elif current_vel_x < 0:
                    distance_to_left_wall = ball_x - ball_radius
                    if distance_to_left_wall > 0:
                        time_to_left_wall = (
                            distance_to_left_wall / abs(current_vel_x)
                            if current_vel_x < 0
                            else float("inf")
                        )
                        if (
                            0 < time_to_left_wall < WALL_BOUNCE_THRESHOLD
                            and time_to_left_wall < time_to_paddle
                        ):
                            self._logger.debug(
                                f"[FIXED TARGET WALL CHECK] Мяч очень близко к левой стене! "
                                f"time_to_left_wall={time_to_left_wall:.1f} < {WALL_BOUNCE_THRESHOLD}, "
                                f"сбрасываем цель для пересчета"
                            )
                            self.target_tracker.reset_target_position()
                            self.target_tracker.update_saved_velocity(current_vel_x)
                            return None

            self.target_tracker.update_saved_velocity(current_vel_x)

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
                distance_to_old_target = abs(current_x - target_pos)
                distance_to_new_target = abs(current_x - new_target_pos)

                if (
                    abs(new_target_pos - target_pos) > 10
                    or distance_to_new_target < distance_to_old_target - 5
                ):
                    self._logger.debug(
                        f"[FIXED TARGET] Динамическая корректировка: мяч близко (distance_to_paddle={distance_to_paddle_y:.1f}px), "
                        f"старая цель={target_pos:.1f}px, новая цель={new_target_pos:.1f}px"
                    )
                    target_pos = new_target_pos
                    self.target_tracker.set_target_position(
                        target_pos, "dynamic_correction", self._logger, current_x
                    )

        target_pos = self._clamp_paddle_position(target_pos)

        distance_to_target = abs(current_x - target_pos)
        ball_y = (
            self.current_game_state.ball_position.y if self.current_game_state else 0
        )
        paddle_y = (
            self.current_game_state.paddle_position.y if self.current_game_state else 0
        )
        distance_to_paddle = paddle_y - ball_y if ball_y < paddle_y else 0
        is_critical = (
            distance_to_paddle < 50
            or target_pos < 100
            or target_pos > self.screen_width - 100
        )

        tolerance = self._get_adaptive_tolerance(
            ball_vel_y, distance_to_target, paddle_speed, is_critical
        )

        ball_y = (
            self.current_game_state.ball_position.y if self.current_game_state else 0
        )
        paddle_y = (
            self.current_game_state.paddle_position.y if self.current_game_state else 0
        )
        distance_to_paddle = paddle_y - ball_y if ball_y < paddle_y else 0

        is_critical = (
            distance_to_paddle < 50
            or target_pos < 100
            or target_pos > self.screen_width - 100
        )
        buffer_zone = 0 if is_critical else paddle_speed * 0.15

        self._logger.debug(
            f"[FIXED TARGET] current_x={current_x:.1f}, target_pos={target_pos:.1f}, "
            f"distance={distance_to_target:.1f}px, tolerance={tolerance}, buffer_zone={buffer_zone:.1f}"
        )

        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        frames_available = (
            max(1, int(time_to_paddle)) if time_to_paddle != float("inf") else 999
        )
        max_reachable_distance = paddle_speed * frames_available

        should_continue_moving = time_to_paddle > 3 or (
            time_to_paddle > 0 and distance_to_target > max_reachable_distance * 0.8
        )

        if distance_to_target > tolerance + buffer_zone:
            movement = (
                1 if target_pos > current_x else (-1 if target_pos < current_x else 0)
            )
            if movement != 0:
                self._update_loop_tracking(movement, int(current_x), int(target_pos))
                self._update_smoothness_tracking(movement, current_x)
                self._log_paddle_movement(
                    current_x, target_pos, "moving_to_fixed_target", 1.0
                )
                self._logger.debug(
                    f"[FIXED TARGET] Движение: {movement}, distance={distance_to_target:.1f}px"
                )
                return movement
        elif distance_to_target <= tolerance:
            if ball_y >= paddle_y:
                self._logger.debug(f"[FIXED TARGET] Мяч достиг платформы, возвращаем 0")
                return 0

            if time_to_paddle < 1 and distance_to_target <= tolerance:
                self._logger.debug(f"[FIXED TARGET] Мяч очень близко, возвращаем 0")
                return 0

            movement = (
                1 if target_pos > current_x else (-1 if target_pos < current_x else 0)
            )
            if movement != 0:
                self._logger.debug(
                    f"[FIXED TARGET] Мяч еще не достиг платформы, продолжаем движение: {movement}"
                )
                return movement
        else:
            if should_continue_moving and time_to_paddle > 0:
                movement = (
                    1
                    if target_pos > current_x
                    else (-1 if target_pos < current_x else 0)
                )
                if movement != 0:
                    return movement
            self._logger.debug(f"[FIXED TARGET] В буферной зоне, останавливаемся")
            return 0

        return None
