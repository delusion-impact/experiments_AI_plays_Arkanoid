                    current_x = int(self.current_game_state.paddle_position.x)
                    return self._fallback_movement(current_x)
                return 0
            # Если это не число или невалидное значение - возвращаем 0
            self._logger.error(
                f"[CRITICAL ERROR] move_paddle_towards вернул невалидное значение: {movement} (тип: {type(movement)}). "
                f"Исправляем на 0."
            )
            return 0

        return movement

    def _get_adaptive_tolerance(
        self,
        ball_vel_y: float,
        distance_to_target: float,
        paddle_speed: int,
        is_critical: bool,
    ) -> int:
        """
        Вычисляет адаптивный допуск на основе скорости мяча, расстояния и критичности.

        ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Упрощенная формула согласно анализу.
        Согласно анализу, tolerance должен быть примерно paddle_speed / 3 (17-20 для скорости 52-60).

        Args:
            ball_vel_y: Вертикальная скорость мяча (px/кадр)
            distance_to_target: Расстояние до целевой позиции (px)
            paddle_speed: Скорость платформы (px/кадр)
            is_critical: Критическая ситуация (мяч близко или в углу)

        Returns:
            Адаптивный tolerance в пикселях
        """
        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Простая формула согласно анализу
        # tolerance = paddle_speed / 3 (как указано в анализе)
        # Это дает примерно 17-20 для скорости 52-60 px/кадр

        base_tolerance = paddle_speed // 3

        # Минимальные значения для обеспечения работоспособности
        if base_tolerance < 10:
            base_tolerance = 10

        # Для критических случаев немного уменьшаем tolerance для точности
        if is_critical:
            tolerance = max(12, int(base_tolerance * 0.85))
        else:
            tolerance = base_tolerance

        # Небольшая корректировка на основе скорости мяча (но не слишком агрессивная)
        # Если мяч очень быстрый, немного увеличиваем tolerance
        if abs(ball_vel_y) > 10:
            tolerance = int(tolerance * 1.1)
        elif abs(ball_vel_y) < 5:
            tolerance = int(tolerance * 0.95)

        # Ограничиваем разумными пределами
        if is_critical:
            final_tolerance = max(12, min(tolerance, 22))
        else:
            final_tolerance = max(15, min(tolerance, 25))

        self._logger.debug(
            f"[ADAPTIVE TOLERANCE] ball_vel_y={ball_vel_y:.1f}, distance={distance_to_target:.1f}, "
            f"paddle_speed={paddle_speed}px/frame, base={base_tolerance}, final={final_tolerance}, "
            f"is_critical={is_critical}"
        )

        return final_tolerance

    def _proactive_center_movement(self, current_x: int, ball_y: float) -> int:
        """
        Упреждающее движение к центру при неопределенности.

        Если мяч далеко и движется от платформы, возвращаемся к центру,
        готовясь к новой атаке.

        Args:
            current_x: Текущая X-координата платформы
            ball_y: Y-координата мяча

        Returns:
            Направление движения (-1, 0, 1) или 0 если движение не требуется
        """
        if not self.current_game_state:
            return 0

        paddle_y = self.current_game_state.paddle_position.y
        field_height = self.screen_height

        # Если мяч далеко (в верхней трети поля) и выше платформы
        if ball_y < field_height * 0.3 and ball_y < paddle_y:
            center = self.screen_width // 2
            distance_to_center = abs(current_x - center)

            # Если достаточно далеко от центра - двигаемся к нему
            if distance_to_center > 50:
                movement = (
                    1 if center > current_x else (-1 if center < current_x else 0)
                )
                self._logger.debug(
                    f"[PROACTIVE CENTER] Мяч далеко ({ball_y:.1f}px), "
                    f"двигаемся к центру: current_x={current_x}, center={center}, "
                    f"movement={movement}"
                )
                return movement

        return 0

    def _clamp_paddle_position(self, position: int) -> int:
        """
        Ограничивает позицию платформы границами экрана.

        Args:
            position: Позиция платформы

        Returns:
            Ограниченная позиция платформы
        """
        paddle_half_width = self.paddle_width // 2
        min_x = paddle_half_width
        max_x = self.screen_width - paddle_half_width

        clamped = max(min_x, min(max_x, position))

        if clamped != position:
            self._logger.debug(
                f"[POSITION CLAMP] Позиция {position} ограничена до {clamped} "
                f"(границы: {min_x} - {max_x})"
            )

        return clamped
