            )
        else:
            self.smoothness_system["smoothness_penalty"] = max(
                0.0, self.smoothness_system["smoothness_penalty"] - 0.05
            )

        distance_to_optimal = abs(optimal_x - current_x)
        min_movement_distance = self.smoothness_system["min_movement_distance"]

        # КРИТИЧНО: Логируем обычное движение для диагностики
        self._logger.debug(
            f"[NORMAL MOVEMENT] current_x={current_x:.1f}, optimal_x={optimal_x:.1f}, "
            f"distance={distance_to_optimal:.1f}px, min_movement_distance={min_movement_distance:.1f}, "
            f"precision_tolerance={precision_tolerance}, paddle_speed={paddle_speed}"
        )

        if distance_to_optimal < min_movement_distance:
            if distance_to_optimal <= precision_tolerance:
                self._logger.debug(
                    f"[NORMAL MOVEMENT] Расстояние слишком мало ({distance_to_optimal:.1f}px <= {precision_tolerance}), "
                    f"возвращаем 0"
                )
                return 0
            else:
                smooth_movement = self._calculate_smooth_movement(
                    current_x, optimal_x, distance_to_optimal
                )
                self._logger.debug(
                    f"[NORMAL MOVEMENT] Плавное движение: {smooth_movement} "
                    f"(distance={distance_to_optimal:.1f}px < min_movement={min_movement_distance:.1f}px)"
                )
                return smooth_movement
        elif distance_to_optimal <= precision_tolerance:
            self._logger.debug(
                f"[NORMAL MOVEMENT] В пределах точности ({distance_to_optimal:.1f}px <= {precision_tolerance}), "
                f"возвращаем 0"
            )
            return 0
        else:
            # Адаптивная скорость
            adjusted_paddle_speed = paddle_speed
            if self.current_game_state:
                ball_speed = self.current_game_state.ball_speed
                speed_multiplier = self.learning_system.get_adaptive_paddle_speed(
                    ball_speed, distance_to_optimal
                )
                base_speed_multiplier = 10.0
                if distance_to_optimal > 150:
                    base_speed_multiplier = 15.0
                elif distance_to_optimal > 100:
                    base_speed_multiplier = 12.0

                adjusted_paddle_speed = int(paddle_speed * base_speed_multiplier)
                adjusted_paddle_speed = max(
                    int(paddle_speed * 0.8), adjusted_paddle_speed
                )

            movement = self.position_optimizer.calculate_paddle_movement(
                current_x, optimal_x, adjusted_paddle_speed
            )

            if movement == 0 and optimal_x != current_x:
                self._logger.debug(
                    f"[NORMAL MOVEMENT] position_optimizer вернул 0, но optimal_x != current_x, "
                    f"используем fallback"
                )
                movement = self._fallback_movement(current_x, paddle_speed)

            self._update_loop_tracking(movement, current_x, optimal_x)
            self._update_smoothness_tracking(movement, current_x)

            self._logger.debug(
                f"[NORMAL MOVEMENT] Движение: {movement} (влево=-1, вправо=1, стоп=0), "
                f"distance={distance_to_optimal:.1f}px, adjusted_speed={adjusted_paddle_speed}"
            )

            return movement

    def _fallback_movement(self, current_x: int, paddle_speed: int = 60) -> int:
        """
        Резервное движение платформы.

        Args:
            current_x: Текущая X-координата платформы
            paddle_speed: Скорость движения платформы (по умолчанию 60)

        Returns:
            Смещение платформы (-1, 0, 1)
        """
        if not self.current_game_state:
            self._logger.debug("[FALLBACK] Нет game_state, возвращаем 0")
            return 0

        ball_x = self.current_game_state.ball_position.x
        ball_y = self.current_game_state.ball_position.y
        vel_x = self.current_game_state.ball_velocity.x
        vel_y = self.current_game_state.ball_velocity.y
        paddle_y = self.current_game_state.paddle_position.y

        if vel_y > 0:
            time_to_paddle = (paddle_y - ball_y) / vel_y if vel_y != 0 else 0
            if time_to_paddle > 0:
                predicted_x = ball_x + vel_x * time_to_paddle

                ball_radius = self.config.ball.radius
                while (
                    predicted_x < ball_radius
                    or predicted_x > self.screen_width - ball_radius
                ):
                    if predicted_x < ball_radius:
                        predicted_x = 2 * ball_radius - predicted_x
                        vel_x = abs(vel_x)
                    elif predicted_x > self.screen_width - ball_radius:
                        predicted_x = (
                            2 * (self.screen_width - ball_radius) - predicted_x
                        )
                        vel_x = -abs(vel_x)
                target_x = predicted_x
            else:
                target_x = ball_x
        else:
            prediction_factor = abs(vel_x) * 2
            if vel_x > 0:
                target_x = ball_x + prediction_factor
            elif vel_x < 0:
                target_x = ball_x - prediction_factor
            else:
                target_x = ball_x

        # КРИТИЧНО: Ограничиваем целевую позицию границами экрана
        target_x = self._clamp_paddle_position(int(target_x))

        distance = target_x - current_x
        # ✅ ИСПРАВЛЕНО: Используем адаптивный tolerance вместо фиксированного
        tolerance = self._get_adaptive_tolerance(
            (
                vel_y if vel_y != 0 else 5.0
            ),  # Используем скорость мяча или значение по умолчанию
            abs(distance),
            paddle_speed,
            False,  # fallback не критический случай
        )

        # КРИТИЧНО: Логируем fallback движение для диагностики
        self._logger.debug(
            f"[FALLBACK] current_x={current_x:.1f}, target_x={target_x:.1f}, "
            f"distance={abs(distance):.1f}px, tolerance={tolerance}, "
            f"ball=({ball_x:.1f},{ball_y:.1f}), vel=({vel_x:.1f},{vel_y:.1f})"
        )

        if abs(distance) <= tolerance:
            self._logger.debug(f"[FALLBACK] В пределах tolerance, возвращаем 0")
            return 0

        movement = 1 if distance > 0 else -1
        self._logger.debug(f"[FALLBACK] Движение: {movement} (влево=-1, вправо=1)")
        return movement

    def _detect_loop_pattern(self) -> bool:
        """
        Обнаруживает зацикливание в движениях платформы.

        Returns:
            True, если обнаружено зацикливание
        """
        history = self.loop_prevention_system["movement_history"]
        threshold = self.loop_prevention_system["loop_detection_threshold"]

        if len(history) < threshold * 2:
            return False

        recent_movements = history[-threshold:]
        movement_counts: Dict[int, int] = {}
        for movement in recent_movements:
            movement_counts[movement] = movement_counts.get(movement, 0) + 1

        max_count = max(movement_counts.values())
        if max_count >= threshold * 0.8:
            return True

        position_history = self.loop_prevention_system["position_history"]
        if len(position_history) >= 10:
            recent_positions = position_history[-10:]
            if len(set(recent_positions[-8:])) <= 2:
                return True

        return False

    def _change_strategy_if_looping(self) -> None:
        """Меняет стратегию при обнаружении зацикливания."""
        if not self._detect_loop_pattern():
            return

        if self.loop_prevention_system["strategy_change_cooldown"] > 0:
            self.loop_prevention_system["strategy_change_cooldown"] -= 1
            return

        strategies = self.loop_prevention_system["alternative_strategies"]
        idx = self.loop_prevention_system["current_strategy_index"]
        self.loop_prevention_system["current_strategy_index"] = (idx + 1) % len(
