                        vel_x_change = abs(current_vel_x - self._last_ball_velocity.x)
                        if vel_x_change < 15 or vel_y_direction_change:
                            brick_bounce_detected_here = True

            # Проверяем, не сменил ли мяч направление (отскок от верхней границы или кирпича)
            last_vel_y = self.separation_zone_tracker.last_ball_vel_y
            if (
                last_vel_y is not None
                and last_vel_y <= 0  # мяч двигался вверх
                and ball_vel_y > 0
            ):  # мяч теперь двигается вниз
                # Мяч сменил направление - сбрасываем старую цель и устанавливаем новую
                self._logger.debug(
                    f"[NEW TARGET] Мяч сменил направление, сбрасываем старую цель и устанавливаем новую"
                )
                self.target_tracker.reset_target_position()
            elif (
                last_vel_y is not None
                and last_vel_y > 0  # мяч двигался вниз
                and ball_vel_y < 0
            ):  # мяч теперь двигается вверх (отскок от кирпича!)
                # КРИТИЧНО: Мяч отскочил от кирпича вверх - траектория изменилась!
                self._logger.debug(
                    f"[NEW TARGET] Мяч отскочил от кирпича! vel_y изменился с {last_vel_y:.1f} (вниз) на {ball_vel_y:.1f} (вверх), "
                    f"сбрасываем цель и пересчитываем"
                )
                self.target_tracker.reset_target_position()
            elif brick_bounce_detected_here:
                # КРИТИЧНО: Обнаружен отскок от блока по изменению позиции/скорости
                self._logger.debug(
                    f"[NEW TARGET] Обнаружен отскок от блока в зоне разделения! "
                    f"Сбрасываем цель и пересчитываем"
                )
                self.target_tracker.reset_target_position()
            else:
                # КРИТИЧНО: В зоне разделения пересчитываем цель каждый шаг для учета отскоков от стен
                # Это позволяет платформе реагировать на изменения траектории
                if in_separation_zone:
                    # Проверяем, изменилась ли траектория мяча (например, после отскока от стены)
                    if self.current_game_state:
                        current_vel_x = (
                            self.current_game_state.ball_velocity.x
                            if hasattr(self.current_game_state, "ball_velocity")
                            else 0
                        )
                        saved_vel_x = self.target_tracker.get_saved_velocity()
                        # Если горизонтальная скорость изменилась - пересчитываем цель
                        # УМЕНЬШЕНО порог с 1 до 0.5 для более чувствительного обнаружения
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
                            # Траектория не изменилась - не пересчитываем
                            return None
                else:
                    # Вне зоны разделения - не пересчитываем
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

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ (Задача 2): Проверяем, что optimal_x не равен текущей позиции платформы
        # Если равен - это означает, что get_optimal_paddle_position() вернул текущую позицию вместо предсказанной
        if abs(optimal_x - current_x) < 1.0:
            # optimal_x совпадает с current_x - вычисляем предсказанную позицию приземления напрямую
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

                # Используем предсказанную позицию приземления вместо текущей позиции платформы
                optimal_x = int(landing_x)
                self._logger.debug(
                    f"[NEW TARGET] get_optimal_paddle_position вернул текущую позицию ({current_x}), "
                    f"вычисляем предсказанную позицию приземления: {optimal_x}"
                )

        # КРИТИЧНО: Вычисляем time_to_paddle для проверки отскока от стен
        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        # КРИТИЧНО: Специальная обработка для мяча, летящего к стенам
        # Если мяч летит к правой/левой стене и должен отскочить,
        # платформа должна быть максимально справа/слева, чтобы поймать мяч после отскока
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

            # Проверяем, летит ли мяч к правой стене
            if ball_vel_x > 0:  # Мяч движется вправо
                distance_to_right_wall = self.screen_width - ball_radius - ball_x
                # Если мяч близко к правой стене и должен отскочить до достижения платформы
                if distance_to_right_wall > 0:
                    time_to_right_wall = (
                        distance_to_right_wall / ball_vel_x
                        if ball_vel_x > 0
                        else float("inf")
                    )
                    # Если мяч достигнет правой стены до платформы, устанавливаем максимальную правую позицию
                    if time_to_right_wall < time_to_paddle and time_to_right_wall > 0:
                        max_right_x = self.screen_width - self.paddle_width // 2
                        self._logger.debug(
                            f"[WALL BOUNCE DETECTION] Мяч летит к правой стене! "
                            f"time_to_wall={time_to_right_wall:.1f} < time_to_paddle={time_to_paddle:.1f}, "
                            f"устанавливаем максимальную правую позицию: {max_right_x:.1f}"
                        )
                        optimal_x = max_right_x

            # Проверяем, летит ли мяч к левой стене
            elif ball_vel_x < 0:  # Мяч движется влево
                distance_to_left_wall = ball_x - ball_radius
                # Если мяч близко к левой стене и должен отскочить до достижения платформы
                if distance_to_left_wall > 0:
                    time_to_left_wall = (
                        distance_to_left_wall / abs(ball_vel_x)
                        if ball_vel_x < 0
                        else float("inf")
                    )
                    # Если мяч достигнет левой стены до платформы, устанавливаем максимальную левую позицию
                    if time_to_left_wall < time_to_paddle and time_to_left_wall > 0:
                        min_left_x = self.paddle_width // 2
                        self._logger.debug(
                            f"[WALL BOUNCE DETECTION] Мяч летит к левой стене! "
                            f"time_to_wall={time_to_left_wall:.1f} < time_to_paddle={time_to_paddle:.1f}, "
                            f"устанавливаем максимальную левую позицию: {min_left_x:.1f}"
                        )
                        optimal_x = min_left_x

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Улучшенная проверка достижимости цели
        # Учитываем время движения платформы и корректируем цель, если она недостижима
        distance_to_target = abs(current_x - optimal_x)
        MAX_TARGET_DISTANCE = (
            250  # ✅ ИСПРАВЛЕНО: Увеличено до 250px для большей гибкости
        )

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ (Задача 6): Проверяем достижимость с учетом предсказанной позиции приземления
        # Сначала вычисляем предсказанную позицию приземления для сравнения
        predicted_landing_x = None
        if self.current_game_state:
            intersection_point = self.trajectory_predictor.predict_paddle_intersection(
                self.current_game_state, self.current_game_state.paddle_position.y
            )

            if intersection_point is None:
                predicted_landing_x = self._predict_exact_landing_position()
            else:
                predicted_landing_x = intersection_point.x

        # Проверяем достижимость только если мяч действительно летит к платформе
        if (
            time_to_paddle != float("inf")
            and time_to_paddle > 0
            and distance_to_target > 0
        ):
            # КРИТИЧНО: paddle_speed уже в px/кадр
            frames_available = max(1, int(time_to_paddle))
