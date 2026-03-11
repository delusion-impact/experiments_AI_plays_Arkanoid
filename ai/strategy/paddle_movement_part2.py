
        # Проверка состояния
        if not self._validate_state():
            self._logger.debug(
                "[MOVE_PADDLE_CALL] _validate_state вернул False, используем fallback"
            )
            return self._validate_movement(
                self._fallback_movement(current_x, paddle_speed)
            )

        try:
            self._logger.debug(
                "[MOVE_PADDLE_CALL] Начинаем обработку движения платформы"
            )
            ball_y = self.current_game_state.ball_position.y
            ball_vel_y = (
                self.current_game_state.ball_velocity.y
                if hasattr(self.current_game_state, "ball_velocity")
                else 0
            )
            self._logger.debug(
                f"[MOVE_PADDLE_CALL] ball_y={ball_y:.1f}, ball_vel_y={ball_vel_y:.1f}"
            )

            # ✅ ДОБАВЛЕНО: Инициализируем отслеживание в первый раз
            if self._last_ball_position is None and self.current_game_state:
                ball_x = self.current_game_state.ball_position.x
                current_vel_x = (
                    self.current_game_state.ball_velocity.x
                    if hasattr(self.current_game_state, "ball_velocity")
                    else 0
                )
                self._last_ball_position = Point(ball_x, ball_y)
                self._last_ball_velocity = Point(current_vel_x, ball_vel_y)
                self._logger.debug(
                    "[MOVE_PADDLE_CALL] Инициализировано отслеживание позиции/скорости"
                )

            # ✅ ДОБАВЛЕНО: НЕМЕДЛЕННАЯ проверка отскоков ДО всего остального
            brick_bounce_detected = self._detect_brick_bounce()
            if brick_bounce_detected:
                self._logger.debug(
                    "[IMMEDIATE BOUNCE] Отскок обнаружен НЕМЕДЛЕННО в начале! "
                    "Сбрасываем целевую позицию и переходим к установке новой"
                )
                # ✅ ИСПРАВЛЕНО: Используем on_ball_bounce для пересчета цели
                self.target_tracker.on_ball_bounce(self._logger)
                # Не выходим - продолжаем обработку для установки новой цели

            # Обновляем отслеживание для СЛЕДУЮЩЕГО кадра (ВСЕГДА, даже при отскоке)
            if self.current_game_state:
                ball_x = self.current_game_state.ball_position.x
                current_vel_x = (
                    self.current_game_state.ball_velocity.x
                    if hasattr(self.current_game_state, "ball_velocity")
                    else 0
                )
                self._last_ball_position = Point(ball_x, ball_y)
                self._last_ball_velocity = Point(current_vel_x, ball_vel_y)

            # КРИТИЧНО: Проверяем отскоки от верхней границы ДО обработки зон
            # Это обеспечивает немедленную реакцию на отскоки
            last_vel_y = self.separation_zone_tracker.last_ball_vel_y
            if (
                last_vel_y is not None
                and last_vel_y > 0  # мяч двигался вниз на предыдущем кадре
                and ball_vel_y < 0
            ):  # мяч теперь двигается вверх (отскок от верхней границы)
                # Мяч отскочил от верхней границы - сбрасываем цель и НЕМЕДЛЕННО пересчитываем
                self._logger.debug(
                    f"[EARLY BOUNCE DETECTION] Мяч отскочил от верхней границы! "
                    f"vel_y изменился с {last_vel_y:.1f} (вниз) на {ball_vel_y:.1f} (вверх), "
                    f"сбрасываем целевую позицию и немедленно пересчитываем"
                )
                # ✅ ИСПРАВЛЕНО: Используем on_ball_bounce для пересчета цели
                self.target_tracker.on_ball_bounce(self._logger)
                self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
                self.separation_zone_tracker.ball_moving_downward_last_frame = False

                # КРИТИЧНО: НЕМЕДЛЕННО пересчитываем новую цель после отскока
                # Это позволяет платформе быстро адаптироваться к изменению траектории
                zones = self.zone_handler.calculate_zones()
                emergency_result = self._set_new_target(
                    current_x, paddle_speed, ball_y, ball_vel_y, zones
                )
                if emergency_result is not None:
                    self._logger.debug(
                        f"[BOUNCE RECOVERY] Новая цель установлена после отскока, "
                        f"движение: {emergency_result}"
                    )
                    return self._validate_movement(emergency_result)

                # Если не удалось установить цель (мяч движется вверх) -
                # упреждающее движение к центру для подготовки к следующей атаке
                center_movement = self._proactive_center_movement(current_x, ball_y)
                if center_movement != 0:
                    self._logger.debug(
                        f"[BOUNCE RECOVERY] Мяч движется вверх, двигаемся к центру: {center_movement}"
                    )
                    return self._validate_movement(center_movement)

                # Если ничего не подошло - останавливаемся
                return self._validate_movement(0)

            # КРИТИЧНО: Проверяем отскоки от блоков ДО обработки зон
            # Это обеспечивает немедленную реакцию на отскоки от блоков
            if brick_bounce_detected:
                # Мяч отскочил от блока - сбрасываем цель и НЕМЕДЛЕННО пересчитываем
                self._logger.debug(
                    f"[BRICK BOUNCE RECOVERY] Мяч отскочил от блока! "
                    f"Сбрасываем целевую позицию и немедленно пересчитываем"
                )
                # ✅ ИСПРАВЛЕНО: Используем on_ball_bounce для пересчета цели
                self.target_tracker.on_ball_bounce(self._logger)
                self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
                self.separation_zone_tracker.ball_moving_downward_last_frame = (
                    ball_vel_y > 0
                )

                # КРИТИЧНО: НЕМЕДЛЕННО пересчитываем новую цель после отскока от блока
                # Это позволяет платформе быстро адаптироваться к изменению траектории
                zones = self.zone_handler.calculate_zones()
                emergency_result = self._set_new_target(
                    current_x, paddle_speed, ball_y, ball_vel_y, zones
                )
                if emergency_result is not None:
                    self._logger.debug(
                        f"[BRICK BOUNCE RECOVERY] Новая цель установлена после отскока от блока, "
                        f"движение: {emergency_result}"
                    )
                    return self._validate_movement(emergency_result)

                # Если не удалось установить цель (мяч движется вверх) -
                # упреждающее движение к центру для подготовки к следующей атаке
                center_movement = self._proactive_center_movement(current_x, ball_y)
                if center_movement != 0:
                    self._logger.debug(
                        f"[BRICK BOUNCE RECOVERY] Мяч движется вверх, двигаемся к центру: {center_movement}"
                    )
                    return self._validate_movement(center_movement)

                # Если ничего не подошло - останавливаемся
                return self._validate_movement(0)

            # Обработка зоны кубиков
            zones = self.zone_handler.calculate_zones()
            if ball_y < zones["separation_zone_start"]:
                bricks_count = (
                    len(self.current_game_state.remaining_bricks)
                    if self.current_game_state
                    else 50
                )
                is_last_brick = bricks_count == 1
                if not is_last_brick:
                    result = self.zone_handler.handle_bricks_zone(
                        ball_y, self.current_game_state
                    )
                    return self._validate_movement(result)

            # Обработка потерянного мяча
            lost_ball_result = self._handle_lost_ball(ball_y, current_x)
            if lost_ball_result is not None:
                return self._validate_movement(lost_ball_result)

            # Обработка зоны разделения
            separation_result = self.zone_handler.handle_separation_zone(
                ball_y, ball_vel_y, zones, self.current_game_state
            )
            if separation_result is not None:
                return self._validate_movement(separation_result)

            # Фиксация целевой позиции
            fixed_target_result = self._handle_fixed_target(
                current_x, paddle_speed, ball_y, ball_vel_y, zones
            )
            if fixed_target_result is not None:
                return self._validate_movement(fixed_target_result)

            # Установка новой цели
            new_target_result = self._set_new_target(
                current_x, paddle_speed, ball_y, ball_vel_y, zones
            )
            if new_target_result is not None:
                return self._validate_movement(new_target_result)

            # Обычная логика движения
            return self._validate_movement(
                self._handle_normal_movement(current_x, paddle_speed)
            )

        except Exception as e:
            self._logger.error(f"Ошибка при движении платформы: {e}", exc_info=True)
            return self._validate_movement(
                self._fallback_movement(current_x, paddle_speed)
            )

    def _validate_state(self) -> bool:
        """
        Проверяет валидность состояния для движения платформы.

