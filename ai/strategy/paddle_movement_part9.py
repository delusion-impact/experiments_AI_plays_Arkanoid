            strategies
        )

        self.loop_prevention_system["strategy_change_cooldown"] = 10
        self.loop_prevention_system["movement_history"] = []
        self.loop_prevention_system["position_history"] = []
        self.loop_prevention_system["trajectory_history"] = []

    def _apply_alternative_strategy(self, optimal_position: int) -> int:
        """
        Применяет альтернативную стратегию позиционирования.

        Args:
            optimal_position: Оптимальная позиция

        Returns:
            Скорректированная позиция
        """
        strategy_index = self.loop_prevention_system["current_strategy_index"]
        strategy = self.loop_prevention_system["alternative_strategies"][strategy_index]
        screen_center = self.screen_width // 2

        if strategy == "center_focus":
            return screen_center

        if strategy == "edge_focus":
            if self.current_game_state:
                current_pos = self.current_game_state.paddle_position
                if current_pos:
                    return (
                        self.screen_width - 70 if current_pos.x < screen_center else 70
                    )
            return 70

        return optimal_position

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
        if self.target_tracker.is_target_set():
            effective_min_distance = 30
        else:
            penalty = self.smoothness_system["smoothness_penalty"]
            effective_min_distance = self.smoothness_system["min_movement_distance"] * (
                1 + penalty
            )

        if distance < effective_min_distance:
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
                self.loop_prevention_system["movement_history"][-10:]
            )

        self.loop_prevention_system["position_history"].append(current_x)
        if len(self.loop_prevention_system["position_history"]) > 20:
            self.loop_prevention_system["position_history"] = (
                self.loop_prevention_system["position_history"][-10:]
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
