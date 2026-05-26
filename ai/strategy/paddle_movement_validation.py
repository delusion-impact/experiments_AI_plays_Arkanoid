"""
Валидация, сглаживание и метрики движения платформы.

Содержит методы:
- _detect_jitter, _calculate_smooth_movement
- _update_smoothness_tracking, _update_loop_tracking
- _get_adaptive_tolerance
- _validate_movement
- _proactive_center_movement
- _clamp_paddle_position
"""

import time


class PaddleMovementValidationMixin:
    """
    Миксин для валидации и сглаживания движения.
    """

    def _detect_jitter(self) -> bool:
        """
        Обнаруживает дрожание платформы.

        Returns:
            True, если обнаружено дрожание
        """
        movements = self.smoothness_system["recent_movements"]
        if len(movements) < self.smoothness_system["jitter_threshold"]:
            return False

        direction_changes = 0
        for i in range(1, len(movements)):
            prev = movements[i - 1]
            curr = movements[i]
            if prev != 0 and curr != 0 and prev != curr:
                direction_changes += 1

        threshold = self.smoothness_system["jitter_threshold"]
        if direction_changes >= threshold:
            return True

        movement_changes = self.smoothness_system["movement_changes"]
        if len(movement_changes) >= threshold:
            return True

        positions = self.smoothness_system["recent_positions"]
        if len(positions) >= 5:
            recent_positions = positions[-5:]
            position_variance = max(recent_positions) - min(recent_positions)
            if (
                position_variance < 10
                and len([m for m in movements[-5:] if m != 0]) >= 3
            ):
                return True

        return False

    def _calculate_smooth_movement(
        self, current_x: int, optimal_x: int, distance: float
    ) -> int:
        """
        Вычисляет плавное движение с учетом штрафов за дрожание.

        Args:
            current_x: Текущая позиция платформы
            optimal_x: Оптимальная позиция платформы
            distance: Расстояние до оптимальной позиции

        Returns:
            Направление движения (-1, 0, 1)
        """
        # ✅ СИСТЕМА СГЛАЖИВАНИЯ ПОЛНОСТЬЮ ОТКЛЮЧЕНА ДЛЯ ТЕСТИРОВАНИЯ
        # ✅ ВСЕ ОГРАНИЧЕНИЯ УБРАНЫ
        # is_critical_zone = False
        # if self.current_game_state and self.is_ball_moving_towards_paddle():
        #     ball_y = self.current_game_state.ball_position.y
        #     paddle_y = self.current_game_state.paddle_position.y
        #     ball_vel_y = self.current_game_state.ball_velocity.y
        #
        #     if ball_vel_y > 0:
        #         time_to_meeting = (paddle_y - ball_y) / ball_vel_y
        #         if time_to_meeting < 20:
        #             is_critical_zone = True
        #
        # if is_critical_zone:
        #     # В критической зоне никаких ограничений, двигаемся точно к цели
        #     effective_min_distance = 0
        # elif self.target_tracker.is_target_set():
        #     effective_min_distance = 30
        # else:
        #     penalty = self.smoothness_system["smoothness_penalty"]
        #     effective_min_distance = self.smoothness_system["min_movement_distance"] * (
        #         1 + penalty
        #     )
        #
        # if distance < effective_min_distance:
        #     return 0

        # ✅ СГЛАЖИВАНИЕ ОТКЛЮЧЕНО: Всегда двигаемся точно к цели независимо от расстояния
        if optimal_x > current_x:
            return 1
        elif optimal_x < current_x:
            return -1
        else:
            return 0

        if optimal_x > current_x:
            return 1
        elif optimal_x < current_x:
            return -1
        else:
            return 0

    def _update_loop_tracking(
        self, movement: int, current_x: int, optimal_x: int
    ) -> None:
        """
        Обновляет данные отслеживания зацикливания.

        Args:
            movement: Направление движения
            current_x: Текущая позиция
            optimal_x: Оптимальная позиция
        """
        self.loop_prevention_system["movement_history"].append(movement)
        if len(self.loop_prevention_system["movement_history"]) > 10:
            self.loop_prevention_system["movement_history"] = (
                self.loop_prevention_system["movement_history"][-20:]
            )

        self.loop_prevention_system["position_history"].append(current_x)
        if len(self.loop_prevention_system["position_history"]) > 30:
            self.loop_prevention_system["position_history"] = (
                self.loop_prevention_system["position_history"][-30:]
            )

        if self.current_game_state:
            trajectory_info = {
                "ball_x": self.current_game_state.ball_position.x,
                "ball_y": self.current_game_state.ball_position.y,
                "optimal_x": optimal_x,
                "timestamp": time.time(),
            }
            self.loop_prevention_system["trajectory_history"].append(trajectory_info)
            if len(self.loop_prevention_system["trajectory_history"]) > 10:
                self.loop_prevention_system["trajectory_history"] = (
                    self.loop_prevention_system["trajectory_history"][-5:]
                )

    def _update_smoothness_tracking(self, movement: int, current_x: int) -> None:
        """
        Обновляет данные отслеживания плавности движения.

        Args:
            movement: Направление движения
            current_x: Текущая позиция
        """
        self.smoothness_system["recent_movements"].append(movement)
        if (
            len(self.smoothness_system["recent_movements"])
            > self.smoothness_system["jitter_window"]
        ):
            self.smoothness_system["recent_movements"] = self.smoothness_system[
                "recent_movements"
            ][-self.smoothness_system["jitter_window"] :]

        self.smoothness_system["recent_positions"].append(current_x)
        if (
            len(self.smoothness_system["recent_positions"])
            > self.smoothness_system["jitter_window"]
        ):
            self.smoothness_system["recent_positions"] = self.smoothness_system[
                "recent_positions"
            ][-self.smoothness_system["jitter_window"] :]

        if len(self.smoothness_system["recent_movements"]) >= 2:
            prev_movement = self.smoothness_system["recent_movements"][-2]
            if prev_movement != 0 and movement != 0 and prev_movement != movement:
                self.smoothness_system["movement_changes"].append(time.time())
                current_time = time.time()
                self.smoothness_system["movement_changes"] = [
                    t
                    for t in self.smoothness_system["movement_changes"]
                    if current_time - t < 1.0
                ]

    def _validate_movement(self, movement: int) -> int:
        """
        Валидирует возвращаемое значение движения.

        Args:
            movement: Возвращаемое значение движения

        Returns:
            Валидное направление движения (-1, 0, 1)
        """
        # КРИТИЧНО: Проверяем, что возвращается направление, а не позиция
        if movement not in (-1, 0, 1):
            # Если возвращена позиция (больше 1 или меньше -1), конвертируем в направление
            if isinstance(movement, (int, float)) and abs(movement) > 1:
                # Это позиция, а не направление - логируем ошибку
                self._logger.error(
                    f"[CRITICAL ERROR] move_paddle_towards вернул позицию ({movement}) вместо направления! "
                    f"Исправляем на fallback движение."
                )
                # Используем fallback движение
                if self.current_game_state:
                    current_x = int(self.current_game_state.paddle_position.x)
                    # В этом месте у нас нет доступа к скорости платформы, используем значение по умолчанию
                    return self._fallback_movement(current_x, 60)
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

        ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Минимальный tolerance!
        Платформа должна подходить как можно ближе к цели.

        Args:
            ball_vel_y: Вертикальная скорость мяча (px/кадр)
            distance_to_target: Расстояние до целевой позиции (px)
            paddle_speed: Скорость платформы (px/кадр)
            is_critical: Критическая ситуация (мяч близко или в углу)

        Returns:
            Адаптивный tolerance в пикселях
        """
        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Минимальный tolerance!
        # Платформа не должна останавливаться просто потому что "достаточно близко"
        # Теперь мы проверяем time_to_paddle отдельно, поэтому tolerance может быть маленьким

        if is_critical:
            # В критической ситуации - минимальный допуск (3px)
            return 3

        # Для всех остальных случаев - очень маленький tolerance (5px)
        # Это позволяет платформе максимально близко подойти к цели
        return 5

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
        from ai.config import PaddleConfig

        boundary_offset = (
            self.config.paddle.boundary_offset
            if hasattr(self, "config")
            else PaddleConfig.boundary_offset
        )
        min_x = paddle_half_width + boundary_offset
        max_x = self.screen_width - paddle_half_width - boundary_offset

        clamped = max(min_x, min(max_x, position))

        if clamped != position:
            self._logger.debug(
                f"[POSITION CLAMP] Позиция {position} ограничена до {clamped} "
                f"(границы: {min_x} - {max_x})"
            )

        return clamped
