        if self.current_game_state:
            current_vel_x = (
                self.current_game_state.ball_velocity.x
                if hasattr(self.current_game_state, "ball_velocity")
                else 0
            )

            # КРИТИЧНО: Проверяем отскоки от блоков по изменению позиции/скорости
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

                if ball_y > 30:  # Мяч не у верхней границы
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
                # Отскок от стены - сбрасываем цель
                self.target_tracker.reset_target_position()
                self.target_tracker.update_saved_velocity(current_vel_x)
                return None
            elif brick_bounce_detected_here:
                # Отскок от блока - сбрасываем цель
                self.target_tracker.reset_target_position()
                self.target_tracker.update_saved_velocity(current_vel_x)
                return None

            # ✅ ИСПРАВЛЕНО: Проверка отскока от стены только если мяч ОЧЕНЬ близко к стене
            # Слишком агрессивная проверка мешала платформе достичь цели
            # Проверяем только если мяч достигнет стены в ближайшие 3 кадра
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

            # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Проверяем отскок только если мяч очень близко к стене (менее 3 кадров)
            WALL_BOUNCE_THRESHOLD = 3  # кадров до стены

            if time_to_paddle != float("inf") and time_to_paddle > 0:
                # Проверяем, летит ли мяч к правой стене
                if current_vel_x > 0:  # Мяч движется вправо
                    distance_to_right_wall = self.screen_width - ball_radius - ball_x
                    if distance_to_right_wall > 0:
                        time_to_right_wall = (
                            distance_to_right_wall / current_vel_x
                            if current_vel_x > 0
                            else float("inf")
                        )
                        # ✅ ИСПРАВЛЕНО: Сбрасываем цель ТОЛЬКО если мяч достигнет стены очень скоро (менее 3 кадров)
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

                # Проверяем, летит ли мяч к левой стене
                elif current_vel_x < 0:  # Мяч движется влево
                    distance_to_left_wall = ball_x - ball_radius
                    if distance_to_left_wall > 0:
                        time_to_left_wall = (
                            distance_to_left_wall / abs(current_vel_x)
                            if current_vel_x < 0
                            else float("inf")
                        )
                        # ✅ ИСПРАВЛЕНО: Сбрасываем цель ТОЛЬКО если мяч достигнет стены очень скоро (менее 3 кадров)
                        if (
                            0 < time_to_left_wall < WALL_BOUNCE_THRESHOLD
                            and time_to_left_wall < time_to_paddle
                        ):
                            self._logger.debug(
                                f"[FIXED TARGET WALL CHECK] Мяч очень близко к левой стене! "
                                f"time_to_wall={time_to_left_wall:.1f} < {WALL_BOUNCE_THRESHOLD}, "
                                f"сбрасываем цель для пересчета"
                            )
                            self.target_tracker.reset_target_position()
                            self.target_tracker.update_saved_velocity(current_vel_x)
                            return None

            self.target_tracker.update_saved_velocity(current_vel_x)

        # Двигаемся к зафиксированной позиции
        target_pos = int(current_target)

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Динамическая корректировка позиции при приближении мяча
        # Если мяч очень близко к платформе, пересчитываем целевую позицию для учета изменений траектории
        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Если мяч очень близко к платформе (< 15px по Y), пересчитываем цель
        # Это позволяет платформе адаптироваться к последним изменениям траектории
        if (
            time_to_paddle != float("inf")
            and time_to_paddle > 0
            and distance_to_paddle_y < 15
            and self.current_game_state
        ):
            # Мяч очень близко - пересчитываем целевую позицию
            new_optimal_x = self.get_optimal_paddle_position()
            if new_optimal_x is not None:
                new_target_pos = int(new_optimal_x)
                new_target_pos = self._clamp_paddle_position(new_target_pos)
                distance_to_old_target = abs(current_x - target_pos)
                distance_to_new_target = abs(current_x - new_target_pos)

                # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Обновляем цель, если новая позиция значительно лучше
                # (разница более 10px) ИЛИ новая позиция ближе к текущей позиции платформы
                if (
                    abs(new_target_pos - target_pos) > 10
                    or distance_to_new_target < distance_to_old_target - 5
                ):
                    self._logger.debug(
                        f"[FIXED TARGET] Динамическая корректировка: мяч близко (distance_to_paddle={distance_to_paddle_y:.1f}px), "
                        f"старая цель={target_pos:.1f}px, новая цель={new_target_pos:.1f}px, "
                        f"distance_to_old={distance_to_old_target:.1f}px, distance_to_new={distance_to_new_target:.1f}px"
                    )
                    target_pos = new_target_pos
                    # Обновляем зафиксированную позицию
                    self.target_tracker.set_target_position(
                        target_pos, "dynamic_correction", self._logger, current_x
                    )

        # КРИТИЧНО: Ограничиваем целевую позицию границами экрана
        target_pos = self._clamp_paddle_position(target_pos)

        distance_to_target = abs(current_x - target_pos)
        # КРИТИЧНО: Адаптивный tolerance на основе скорости мяча, расстояния и критичности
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

        # Используем адаптивный tolerance, который учитывает скорость мяча
        tolerance = self._get_adaptive_tolerance(
            ball_vel_y, distance_to_target, paddle_speed, is_critical
        )

        # КРИТИЧНО: Буферная зона для ранней остановки платформы
        # УМЕНЬШЕНО для критических случаев в углах - платформа должна доезжать до цели
        # Отключаем буферную зону, если мяч близко к платформе или в углу
        ball_y = (
            self.current_game_state.ball_position.y if self.current_game_state else 0
        )
        paddle_y = (
            self.current_game_state.paddle_position.y if self.current_game_state else 0
        )
        distance_to_paddle = paddle_y - ball_y if ball_y < paddle_y else 0

        # Если мяч очень близко к платформе (< 50px) или цель в углу - отключаем буферную зону
        is_critical = (
            distance_to_paddle < 50
            or target_pos < 100
            or target_pos > self.screen_width - 100
        )
        buffer_zone = (
            0 if is_critical else paddle_speed * 0.15
