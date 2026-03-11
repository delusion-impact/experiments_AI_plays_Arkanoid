        Returns:
            True, если состояние валидно
        """
        if not self.current_game_state:
            return False

        ball_vel_y = (
            self.current_game_state.ball_velocity.y
            if hasattr(self.current_game_state, "ball_velocity")
            else 0
        )

        if ball_vel_y == 0:
            self._log_paddle_movement(
                self.current_game_state.paddle_position.x,
                self.current_game_state.paddle_position.x,
                "ball_vel_y_zero_warning",
                0.5,
            )

        return True

    def _handle_lost_ball(self, ball_y: float, current_x: int) -> Optional[int]:
        """
        Обрабатывает ситуацию, когда мяч потерян.

        Args:
            ball_y: Y-координата мяча
            current_x: Текущая X-координата платформы

        Returns:
            Смещение платформы или None, если мяч не потерян
        """
        if not self.current_game_state:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        ball_lost = ball_y > paddle_y

        if ball_lost:
            # Фильтрация по уровню выполняется автоматически системой логирования Python
            self._logger.debug(
                f"[PADDLE DEBUG] Мяч потерян (ball_y={ball_y:.1f} > paddle_y={paddle_y:.1f}), "
                f"платформа не двигается"
            )
            self._log_paddle_movement(
                current_x, current_x, "ball_lost_below_paddle", 1.0
            )
            return 0

        return None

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

        # КРИТИЧНО: Проверяем, не потерян ли мяч
        if not self.current_game_state:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        ball_lost = ball_y > paddle_y

        if ball_lost:
            # Мяч потерян - не двигаемся
            return None

        separation_zone_start = zones["separation_zone_start"]
        paddle_zone_start = zones["paddle_zone_start"]
        in_separation_zone = (
            separation_zone_start <= ball_y < paddle_zone_start and ball_vel_y > 0
        )

        # ✅ ИСПРАВЛЕНО: ПРИОРИТЕТНАЯ проверка отскоков в НАЧАЛЕ функции для немедленной реакции
        # Проверяем отскоки от блоков ДО всех других проверок при наличии установленной цели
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
                return None  # Выходим НЕМЕДЛЕННО для пересчета целевой позиции

        # КРИТИЧНО: Проверяем отскок от верхней границы (вниз -> вверх)
        # Если мяч отскочил от верхней границы, нужно сбросить целевую позицию немедленно
        last_vel_y = self.separation_zone_tracker.last_ball_vel_y
        if (
            last_vel_y is not None
            and last_vel_y > 0  # мяч двигался вниз на предыдущем кадре
            and ball_vel_y < 0
        ):  # мяч теперь двигается вверх (отскок от верхней границы)
            # Мяч отскочил от верхней границы - сбрасываем цель немедленно
            self._logger.debug(
                f"[FIXED TARGET] [EARLY BOUNCE DETECTION] Мяч отскочил от верхней границы! "
                f"vel_y изменился с {last_vel_y:.1f} (вниз) на {ball_vel_y:.1f} (вверх), "
                f"сбрасываем целевую позицию и немедленно пересчитываем"
            )
            self.target_tracker.reset_target_position()
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            self.separation_zone_tracker.ball_moving_downward_last_frame = False
            return None  # Возвращаем None, чтобы не двигаться к старой цели

        # КРИТИЧНО: Проверяем смену направления мяча (вверх -> вниз)
        # Если мяч только что начал двигаться вниз после движения вверх,
        # нужно сбросить целевую позицию и пересчитать её
        if (
            last_vel_y is not None
            and last_vel_y <= 0  # мяч двигался вверх на предыдущем кадре
            and ball_vel_y > 0  # мяч теперь двигается вниз
            and in_separation_zone
        ):  # мяч в зоне разделения
            # Мяч сменил направление на движение вниз - сбрасываем цель для пересчета
            self._logger.debug(
                f"[DIRECTION CHANGE] Мяч сменил направление с вверх (vel_y={last_vel_y:.1f}) "
                f"на вниз (vel_y={ball_vel_y:.1f}), сбрасываем целевую позицию"
            )
            self.target_tracker.reset_target_position()
            self.separation_zone_tracker.ball_moving_downward_last_frame = True
            # Обновляем отслеживание направления
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            return None  # Возвращаем None, чтобы установить новую цель

        # Обновляем отслеживание направления
        self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
        if ball_vel_y > 0:
            self.separation_zone_tracker.ball_moving_downward_last_frame = True
        elif ball_vel_y <= 0:
            self.separation_zone_tracker.ball_moving_downward_last_frame = False

        # КРИТИЧНО: Платформа должна двигаться к зафиксированной цели,
        # даже если мяч временно не в зоне разделения (например, близко к платформе)
        # НО только если мяч не потерян и не в зоне кубиков
        if not in_separation_zone:
            # Если мяч в зоне кубиков (выше зоны разделения) - не двигаемся
            if ball_y < separation_zone_start:
                return None
            # Если мяч близко к платформе (ниже зоны разделения, но не потерян) - продолжаем движение к цели
            # Это позволяет платформе завершить движение к зафиксированной позиции

        current_target = self.target_tracker.get_target_position()
        if current_target is None:
            return None

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ V3 (Задача 3): Проверяем, что целевая позиция соответствует предсказанной позиции приземления
        # Если целевая позиция отличается от предсказанной более чем на 50px, используем предсказанную позицию напрямую
        if self.current_game_state:
            intersection_point = self.trajectory_predictor.predict_paddle_intersection(
                self.current_game_state, self.current_game_state.paddle_position.y
            )

            if intersection_point is None:
                predicted_landing_x = self._predict_exact_landing_position()
            else:
                predicted_landing_x = intersection_point.x

            # Если целевая позиция отличается от предсказанной более чем на 50px - используем предсказанную позицию напрямую
            if abs(current_target - predicted_landing_x) > 50:
                self._logger.debug(
                    f"[FIXED TARGET] Целевая позиция ({current_target:.1f}px) не соответствует "
                    f"предсказанной позиции приземления ({predicted_landing_x:.1f}px, разница: {abs(current_target - predicted_landing_x):.1f}px), "
                    f"используем предсказанную позицию напрямую"
                )
                # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ V3: Используем предсказанную позицию напрямую (с ограничением границами)
                # НЕ вызываем get_optimal_paddle_position(), который может снова вернуть неправильную позицию
                corrected_target = self._clamp_paddle_position(int(predicted_landing_x))
                self.target_tracker.set_target_position(
                    corrected_target, "direct_prediction", self._logger, current_x
                )
                current_target = corrected_target
                self._logger.debug(
                    f"[FIXED TARGET] Целевая позиция обновлена: {current_target:.1f}px "
                    f"(используем предсказанную позицию напрямую: {predicted_landing_x:.1f}px)"
                )

        # Проверяем отскоки от стены и кирпичей
