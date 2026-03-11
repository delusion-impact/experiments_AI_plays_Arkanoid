
            # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Используем 90% от доступного времени для учета погрешностей
            # Это более консервативный подход, который гарантирует, что платформа успеет добраться
            # Учитываем также, что платформа может начать движение не сразу
            safety_factor = 0.90  # 90% от доступного времени
            max_reachable_distance = paddle_speed * frames_available * safety_factor

            # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ (Задача 6): Если цель недостижима, но предсказанная позиция приземления достижима, используем предсказанную позицию
            if predicted_landing_x is not None:
                distance_to_predicted = abs(current_x - predicted_landing_x)
                if (
                    distance_to_predicted <= max_reachable_distance
                    and distance_to_target > max_reachable_distance
                ):
                    # Предсказанная позиция достижима, а текущая цель нет - используем предсказанную позицию
                    self._logger.debug(
                        f"[NEW TARGET] Цель недостижима ({distance_to_target:.1f}px > {max_reachable_distance:.1f}px), "
                        f"но предсказанная позиция приземления достижима ({distance_to_predicted:.1f}px <= {max_reachable_distance:.1f}px), "
                        f"используем предсказанную позицию: {predicted_landing_x:.1f}px"
                    )
                    optimal_x = int(predicted_landing_x)
                    distance_to_target = distance_to_predicted

            # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Если цель слишком далеко, корректируем её
            # НО стараемся сохранить направление к оптимальной позиции
            if distance_to_target > max_reachable_distance:
                self._logger.debug(
                    f"[NEW TARGET] Цель недостижима! distance={distance_to_target:.1f}px > "
                    f"reachable={max_reachable_distance:.1f}px (time={time_to_paddle:.1f} frames, "
                    f"frames_available={frames_available}, paddle_speed={paddle_speed})"
                )

                # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Корректируем цель, сохраняя направление
                # Если оптимальная позиция справа - двигаемся максимально вправо, но не дальше достижимого
                # Если оптимальная позиция слева - двигаемся максимально влево, но не дальше достижимого
                if optimal_x > current_x:
                    # Цель справа - ограничиваем максимальным достижимым расстоянием вправо
                    optimal_x = current_x + int(max_reachable_distance)
                    self._logger.debug(
                        f"[NEW TARGET] Скорректирована цель вправо: {optimal_x:.1f}px "
                        f"(было дальше, теперь достижимо за {frames_available} кадров)"
                    )
                else:
                    # Цель слева - ограничиваем максимальным достижимым расстоянием влево
                    optimal_x = current_x - int(max_reachable_distance)
                    self._logger.debug(
                        f"[NEW TARGET] Скорректирована цель влево: {optimal_x:.1f}px "
                        f"(было дальше, теперь достижимо за {frames_available} кадров)"
                    )
                distance_to_target = abs(current_x - optimal_x)

                # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Если после коррекции цель все еще слишком далеко,
                # используем более агрессивную коррекцию (80% от времени)
                if distance_to_target > max_reachable_distance * 1.1:
                    safety_factor_aggressive = 0.80
                    max_reachable_distance_aggressive = (
                        paddle_speed * frames_available * safety_factor_aggressive
                    )
                    if optimal_x > current_x:
                        optimal_x = current_x + int(max_reachable_distance_aggressive)
                    else:
                        optimal_x = current_x - int(max_reachable_distance_aggressive)
                    distance_to_target = abs(current_x - optimal_x)
                    self._logger.debug(
                        f"[NEW TARGET] Применена агрессивная коррекция: {optimal_x:.1f}px "
                        f"(max_reachable={max_reachable_distance_aggressive:.1f}px)"
                    )

        # Жесткое ограничение максимального расстояния (200px согласно анализу)
        if distance_to_target > MAX_TARGET_DISTANCE:
            self._logger.debug(
                f"[NEW TARGET] Расстояние до цели слишком большое ({distance_to_target:.1f}px > {MAX_TARGET_DISTANCE}px), "
                f"ограничиваем до {MAX_TARGET_DISTANCE}px"
            )
            if optimal_x > current_x:
                optimal_x = current_x + MAX_TARGET_DISTANCE
            else:
                optimal_x = current_x - MAX_TARGET_DISTANCE

        # КРИТИЧНО: Ограничиваем целевую позицию границами экрана
        optimal_x = self._clamp_paddle_position(int(optimal_x))

        # Сохраняем целевую позицию
        if self.current_game_state:
            current_vel_x = (
                self.current_game_state.ball_velocity.x
                if hasattr(self.current_game_state, "ball_velocity")
                else 0
            )
            # ✅ ИСПРАВЛЕНО: Передаем current_x для проверки максимального расстояния
            self.target_tracker.set_target_position(
                int(optimal_x), "new_target", self._logger, current_x
            )
            self.target_tracker.update_saved_velocity(current_vel_x)
            # КРИТИЧНО: Обновляем отслеживание направления мяча
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            self.separation_zone_tracker.ball_moving_downward_last_frame = True

        target_pos = int(optimal_x)
        distance_to_target = abs(current_x - target_pos)

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ (Задача 5): Добавляем логирование предсказанной позиции приземления для диагностики
        if self.current_game_state:
            intersection_point = self.trajectory_predictor.predict_paddle_intersection(
                self.current_game_state, self.current_game_state.paddle_position.y
            )

            if intersection_point is None:
                predicted_landing_x = self._predict_exact_landing_position()
            else:
                predicted_landing_x = intersection_point.x

            # Логируем предсказанную позицию и сравнение с целевой позицией
            position_diff = abs(target_pos - predicted_landing_x)
            self._logger.debug(
                f"[NEW TARGET] Установлена новая цель: current_x={current_x:.1f}, target_pos={target_pos:.1f}, "
                f"predicted_landing_x={predicted_landing_x:.1f}, position_diff={position_diff:.1f}px, "
                f"distance={distance_to_target:.1f}px, ball_y={ball_y:.1f}, ball_vel_y={ball_vel_y:.1f}, paddle_speed={paddle_speed}"
            )

            # Предупреждение, если целевая позиция сильно отличается от предсказанной
            if position_diff > 50:
                self._logger.warning(
                    f"[NEW TARGET] ⚠️ Целевая позиция ({target_pos:.1f}px) сильно отличается от "
                    f"предсказанной позиции приземления ({predicted_landing_x:.1f}px, разница: {position_diff:.1f}px)"
                )
        else:
            # КРИТИЧНО: Логируем установку новой цели для диагностики (fallback)
            self._logger.debug(
                f"[NEW TARGET] Установлена новая цель: current_x={current_x:.1f}, target_pos={target_pos:.1f}, "
                f"distance={distance_to_target:.1f}px, ball_y={ball_y:.1f}, ball_vel_y={ball_vel_y:.1f}, paddle_speed={paddle_speed}"
            )

        if target_pos == current_x:
            self._logger.debug(
                f"[NEW TARGET] Цель совпадает с текущей позицией, возвращаем 0"
            )
            return 0

        if distance_to_target <= 25:
            self._logger.debug(
                f"[NEW TARGET] Расстояние до цели слишком мало ({distance_to_target:.1f}px <= 25), "
                f"возвращаем 0"
            )
            return 0

        movement = (
            1 if target_pos > current_x else (-1 if target_pos < current_x else 0)
        )
        if movement == 0:
            self._logger.debug(
                f"[NEW TARGET] Не удалось определить направление, используем fallback"
            )
            return self._fallback_movement(current_x, paddle_speed)

        self._update_loop_tracking(movement, int(current_x), int(target_pos))
        self._update_smoothness_tracking(movement, current_x)
        self._log_paddle_movement(current_x, target_pos, "moving_to_new_target", 0.9)
        self._logger.debug(
            f"[NEW TARGET] Движение: {movement} (влево=-1, вправо=1, стоп=0), "
            f"distance={distance_to_target:.1f}px"
        )
        return movement

    def _handle_normal_movement(self, current_x: int, paddle_speed: int) -> int:
        """
        Обрабатывает обычную логику движения платформы.

        Args:
            current_x: Текущая X-координата платформы
            paddle_speed: Скорость движения платформы

        Returns:
            Смещение платформы (-1, 0, 1)
        """
        optimal_x = self.get_optimal_paddle_position()

        if optimal_x is None:
            return self._fallback_movement(current_x, paddle_speed)

        # КРИТИЧНО: Ограничиваем оптимальную позицию границами экрана
        optimal_x = self._clamp_paddle_position(int(optimal_x))

        # Проверяем зацикливание
        if not self.target_tracker.is_target_set():
            self._change_strategy_if_looping()
            if self.loop_prevention_system["strategy_change_cooldown"] == 0:
                optimal_x = self._apply_alternative_strategy(optimal_x)
                if optimal_x is None:
                    return self._fallback_movement(current_x, paddle_speed)
                # КРИТИЧНО: Ограничиваем альтернативную стратегию тоже
                optimal_x = self._clamp_paddle_position(int(optimal_x))

        # Проверяем дрожание
        jitter_detected = self._detect_jitter()
        precision_tolerance = 2
        if jitter_detected:
            precision_tolerance = max(5, precision_tolerance + 2)
            self.smoothness_system["smoothness_penalty"] = min(
                1.0, self.smoothness_system["smoothness_penalty"] + 0.1
