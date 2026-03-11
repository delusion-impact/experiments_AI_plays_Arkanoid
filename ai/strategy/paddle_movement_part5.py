        )  # Минимальная буферная зона только для некритических случаев

        # КРИТИЧНО: Логируем для диагностики проблем с движением
        # Фильтрация по уровню выполняется автоматически системой логирования Python
        self._logger.debug(
            f"[FIXED TARGET] current_x={current_x:.1f}, target_pos={target_pos:.1f}, "
            f"distance={distance_to_target:.1f}px, tolerance={tolerance}, buffer_zone={buffer_zone:.1f}, "
            f"in_separation_zone={in_separation_zone}, ball_y={ball_y:.1f}, "
            f"paddle_speed={paddle_speed}"
        )

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Рассчитываем время до приземления мяча
        # Платформа должна продолжать движение, пока мяч не достигнет платформы
        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Проверяем, может ли платформа достичь цели за оставшееся время
        # Если мяч очень близко к платформе (< 3 кадров), продолжаем движение даже при малом расстоянии
        frames_available = (
            max(1, int(time_to_paddle)) if time_to_paddle != float("inf") else 999
        )
        max_reachable_distance = paddle_speed * frames_available

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Если мяч еще не достиг платформы, продолжаем движение
        # Останавливаемся ТОЛЬКО если:
        # 1. Мяч очень близко к платформе (менее 3 кадров) И мы близко к цели (distance <= tolerance)
        # 2. ИЛИ мяч уже достиг платформы (ball_y >= paddle_y)
        should_continue_moving = time_to_paddle > 3 or (  # Мяч еще далеко от платформы
            time_to_paddle > 0 and distance_to_target > max_reachable_distance * 0.8
        )  # Платформа еще не достигла 80% от максимально достижимого расстояния

        # КРИТИЧНО: Используем буферную зону для более плавной остановки
        if distance_to_target > tolerance + buffer_zone:
            # Достаточно далеко - двигаемся к цели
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
                    f"[FIXED TARGET] Движение: {movement} (влево=-1, вправо=1, стоп=0), "
                    f"distance={distance_to_target:.1f}px > tolerance+buffer={tolerance+buffer_zone:.1f}, "
                    f"time_to_paddle={time_to_paddle:.1f} frames"
                )
                return movement
        elif distance_to_target <= tolerance:
            # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ (Задача 4): Останавливаемся ТОЛЬКО если мяч достиг платформы ИЛИ очень близко
            if ball_y >= paddle_y:
                # Мяч достиг платформы - останавливаемся
                self._logger.debug(
                    f"[FIXED TARGET] Мяч достиг платформы (ball_y={ball_y:.1f} >= paddle_y={paddle_y:.1f}), "
                    f"возвращаем 0 (стоп)"
                )
                return 0

            if time_to_paddle < 1 and distance_to_target <= tolerance:
                # Мяч очень близко И платформа близко к цели - останавливаемся
                self._logger.debug(
                    f"[FIXED TARGET] Мяч очень близко (time_to_paddle={time_to_paddle:.1f} < 1) И "
                    f"платформа близко к цели (distance={distance_to_target:.1f}px <= tolerance={tolerance}), "
                    f"возвращаем 0 (стоп)"
                )
                return 0

            # Мяч еще не достиг платформы - продолжаем движение
            movement = (
                1 if target_pos > current_x else (-1 if target_pos < current_x else 0)
            )
            if movement != 0:
                self._logger.debug(
                    f"[FIXED TARGET] Мяч еще не достиг платформы (time_to_paddle={time_to_paddle:.1f} frames), "
                    f"продолжаем движение: {movement}, distance={distance_to_target:.1f}px"
                )
                return movement
        else:
            # В буферной зоне - проверяем, нужно ли продолжать движение
            if should_continue_moving and time_to_paddle > 0:
                # Мяч еще не достиг платформы - продолжаем движение
                movement = (
                    1
                    if target_pos > current_x
                    else (-1 if target_pos < current_x else 0)
                )
                if movement != 0:
                    self._logger.debug(
                        f"[FIXED TARGET] В буферной зоне, но мяч еще не достиг платформы "
                        f"(time_to_paddle={time_to_paddle:.1f} frames), продолжаем движение: {movement}"
                    )
                    return movement
            # В буферной зоне И мяч близко - останавливаемся раньше, чтобы избежать перелета
            self._logger.debug(
                f"[FIXED TARGET] В буферной зоне! distance={distance_to_target:.1f}px "
                f"(tolerance={tolerance:.1f} < distance <= tolerance+buffer={tolerance+buffer_zone:.1f}), "
                f"time_to_paddle={time_to_paddle:.1f} frames, останавливаемся раньше для предотвращения перелета"
            )
            return 0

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
        # Это дает больше времени на движение для высоких скоростей,
        # но снижает риск неточного предсказания для низких скоростей
        ball_speed = abs(ball_vel_y) if ball_vel_y > 0 else 0
        early_zone_start = self._get_adaptive_early_zone_start(
            ball_speed, separation_zone_start
        )
        in_early_zone = (
            early_zone_start <= ball_y < separation_zone_start and ball_vel_y > 0
        )
        in_target_zone = in_separation_zone or in_early_zone

        # КРИТИЧНО: Устанавливаем новую цель если:
        # 1. Мяч в зоне разделения ИЛИ в ранней зоне И движется вниз (ball_vel_y > 0)
        # 2. Мяч действительно летит к AI (проверяется через ball_vel_y > 0)
        # 3. Цель еще не установлена ИЛИ мяч только что сменил направление на вниз
        if not in_target_zone:
            return None

        # КРИТИЧНО: Дополнительная проверка - мяч должен двигаться вниз (к AI)
        # Это критично, так как AI находится внизу экрана
        if ball_vel_y <= 0:
            # Мяч движется вверх или стоит на месте - не устанавливаем цель
            return None

        # КРИТИЧНО: Проверяем, что мяч действительно приближается к AI
        # AI находится внизу экрана, поэтому мяч должен двигаться вниз
        if not self.current_game_state:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        # Мяч должен быть выше платформы и двигаться вниз
        if ball_y >= paddle_y:
            # Мяч уже на уровне или ниже платформы - слишком поздно
            return None

        # КРИТИЧНО: В зоне разделения всегда пересчитываем цель для учета изменений траектории
        # Это особенно важно для мячей, которые отскакивают от боковых стен ИЛИ от кирпичей
        if self.target_tracker.is_target_set():
            # Получаем текущие координаты и скорость мяча для проверки отскоков
            if not self.current_game_state:
                return None
            ball_x = self.current_game_state.ball_position.x
            current_vel_x = (
                self.current_game_state.ball_velocity.x
                if hasattr(self.current_game_state, "ball_velocity")
                else 0
            )

            # КРИТИЧНО: Проверяем отскоки от блоков по изменению позиции/скорости
            # Это более надежный способ, чем только проверка vel_y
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

                if ball_y > 30:  # Мяч не у верхней границы
                    if (
                        vel_y_direction_change
                        or (position_change > 15 and y_change < -3)
                        or (vel_y_change > 5 and y_change < -3)
                    ):
