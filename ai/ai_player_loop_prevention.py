"""
Модуль предотвращения зацикливания AIPlayer.

Содержит методы для обнаружения и предотвращения зацикливания движений платформы,
а также отслеживания плавности движения.
"""

from typing import Any, Optional

from .ai_player_protocol import AIPlayerProtocol

# Константы для системы предотвращения зацикливания
LOOP_DETECTION_MIN_HISTORY: int = 3
LOOP_VERTICAL_TOLERANCE: int = 15  # ✅ Увеличено с 3 до 15 - детектируем небольшие смещения
LOOP_VERTICAL_VELOCITY_THRESHOLD: int = 5  # ✅ Увеличено с 2 до 5
LOOP_MIN_CEILING_BOUNCES: int = 1  # ✅ Уменьшено с 2 до 1 - срабатываем раньше
LOOP_Y_POSITION_MIN_HISTORY: int = 5
LOOP_Y_VARIANCE_THRESHOLD: int = 70  # ✅ Увеличено с 50 до 70
LOOP_DISTANCE_THRESHOLD: int = 50
LOOP_STRATEGY_CHANGE_COOLDOWN: int = 5  # ✅ Уменьшено с 10 до 5 - быстрее меняем стратегию
LOOP_MOVEMENT_HISTORY_SIZE: int = 10
LOOP_POSITION_HISTORY_SIZE: int = 20
LOOP_TRAJECTORY_HISTORY_SIZE: int = 15
LOOP_PADDLE_EDGE_OFFSET: int = 70
LOOP_BRICK_WIDTH_DEFAULT: int = 60
LOOP_OFFSET_MAGNITUDE: int = 40  # ✅ Увеличено с 30 до 40 - сильнее отклоняем мяч


class AIPlayerLoopPreventionMixin(AIPlayerProtocol):
    """Миксин для методов предотвращения зацикливания AIPlayer."""

    def _check_movement_loop(self) -> bool:
        """Проверяет зацикливание по истории движений платформы"""
        history = self.loop_prevention_system["movement_history"]
        threshold = self.loop_prevention_system["loop_detection_threshold"]
        
        if len(history) < threshold * 2:
            return False
            
        movement_counts: dict[int, int] = {}
        for movement in history:
            movement_counts[movement] = movement_counts.get(movement, 0) + 1
            
        max_count = max(movement_counts.values())
        if max_count >= threshold:
            return True
        return False


    def _check_vertical_trajectories(self) -> bool:
        """Проверяет наличие повторяющихся вертикальных траекторий мяча"""
        trajectory_history = self.loop_prevention_system["trajectory_history"]
        
        if len(trajectory_history) < LOOP_DETECTION_MIN_HISTORY or not self.current_game_state:
            return False
            
        recent_trajectories = trajectory_history[-LOOP_DETECTION_MIN_HISTORY:]
        vertical_count = 0
        
        ball_vel_x = None
        if hasattr(self.current_game_state, "ball_velocity"):
            ball_vel_x = self.current_game_state.ball_velocity.x
            
        for traj in recent_trajectories:
            prev_ball_x = traj.get("ball_x")
            if prev_ball_x is None:
                continue
                
            current_ball_x = self.current_game_state.ball_position.x
            is_vertical = abs(current_ball_x - prev_ball_x) < LOOP_VERTICAL_TOLERANCE
            
            if ball_vel_x is not None:
                is_vertical = is_vertical and abs(ball_vel_x) < LOOP_VERTICAL_VELOCITY_THRESHOLD
                
            if is_vertical:
                vertical_count += 1
                
        return vertical_count >= LOOP_DETECTION_MIN_HISTORY


    def _check_ceiling_bounces(self) -> bool:
        """Проверяет счетчик отскоков от потолка"""
        ceiling_bounces = self.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
        return ceiling_bounces >= LOOP_MIN_CEILING_BOUNCES
        
    def _check_vertical_bounce_loop(self) -> bool:
        """
        Детектор вертикальных отскоков между платформой и потолком.
        Проверяет паттерн когда мяч летает только вертикально без горизонтального смещения.
        """
        trajectory_history = self.loop_prevention_system["trajectory_history"]
        
        if len(trajectory_history) < 8:
            return False
            
        # Берем последние 8 позиций мяча
        recent_positions = trajectory_history[-8:]
        
        # Проверяем горизонтальное смещение за весь период
        min_x = min(pos.get("ball_x", 0) for pos in recent_positions)
        max_x = max(pos.get("ball_x", 0) for pos in recent_positions)
        horizontal_deviation = max_x - min_x
        
        # Если отклонение меньше 5 пикселей - это чистый вертикальный цикл
        if horizontal_deviation < 5:
            # Проверяем что мяч действительно отскакивает между платформой и потолком
            ball_y = self.current_game_state.ball_position.y
            paddle_y = self.current_game_state.paddle_position.y
            
            # Мяч находится в зоне между платформой и потолком
            if 50 < ball_y < paddle_y - 100:
                return True
                
        return False


    def _check_y_position_loop(self) -> bool:
        """Проверяет зацикливание по Y координате мяча"""
        trajectory_history = self.loop_prevention_system["trajectory_history"]
        
        if len(trajectory_history) < LOOP_Y_POSITION_MIN_HISTORY or not self.current_game_state:
            return False
            
        recent_y_positions = [t.get("ball_y", 0) for t in trajectory_history[-LOOP_Y_POSITION_MIN_HISTORY:]]
        if not recent_y_positions:
            return False
            
        y_variance = max(recent_y_positions) - min(recent_y_positions)
        ball_y = self.current_game_state.ball_position.y
        paddle_y = self.current_game_state.paddle_position.y
        ceiling_bounces = self.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
        
        return y_variance < LOOP_Y_VARIANCE_THRESHOLD and ball_y < paddle_y - LOOP_DISTANCE_THRESHOLD and ceiling_bounces >= 1


    def _detect_loop_pattern(self) -> bool:
        """
        Обнаруживает зацикливание в движениях платформы.

        Возвращает True, если обнаружен повторяющийся паттерн движений
        или вертикальные траектории мяча.
        """
        if self._check_movement_loop():
            return True
            
        if self._check_vertical_trajectories():
            return True
            
        if self._check_ceiling_bounces():
            return True
            
        if self._check_y_position_loop():
            return True
            
        if self._check_vertical_bounce_loop():
            return True
            
        return False

    def _change_strategy_if_looping(self) -> None:
        """Меняет стратегию при обнаружении зацикливания."""
        if not self._detect_loop_pattern():
            return

        # Учитываем кулдаун
        if self.loop_prevention_system["strategy_change_cooldown"] > 0:
            self.loop_prevention_system["strategy_change_cooldown"] -= 1
            return

        # Смена стратегии
        strategies = self.loop_prevention_system["alternative_strategies"]
        idx = self.loop_prevention_system["current_strategy_index"]
        self.loop_prevention_system["current_strategy_index"] = (idx + 1) % len(
            strategies
        )
        new_strategy = strategies[self.loop_prevention_system["current_strategy_index"]]

        # ✅ ИСПРАВЛЕНО: Добавлено логирование при срабатывании защиты от зацикливания
        ceiling_bounces = self.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
        if hasattr(self, "_logger"):
            self._logger.warning(
                f"[LOOP PREVENTION] Обнаружено зацикливание! Меняем стратегию на: {new_strategy}, "
                f"ceiling_bounces={ceiling_bounces}"
            )

        # Кулдаун и сброс истории
        self.loop_prevention_system["strategy_change_cooldown"] = LOOP_STRATEGY_CHANGE_COOLDOWN

        self.loop_prevention_system["movement_history"] = []
        self.loop_prevention_system["position_history"] = []
        self.loop_prevention_system["trajectory_history"] = []

        # ✅ ИСПРАВЛЕНО: Сбрасываем счетчик отскоков от потолка при смене стратегии
        self.empty_bounce_tracker["ceiling_bounces"] = 0
        self.empty_bounce_tracker["consecutive_empty_bounces"] = 0

    def _apply_alternative_strategy(self, optimal_position: int) -> int:
        """
        Применяет альтернативную стратегию позиционирования для выхода из зацикливания.
        """
        strategy_index = self.loop_prevention_system["current_strategy_index"]
        strategy = self.loop_prevention_system["alternative_strategies"][strategy_index]
        screen_center = self.screen_width // 2

        if strategy == "center_focus":
            # Фокусируемся на центре экрана
            return screen_center

        if strategy == "edge_focus":
            # Фокусируемся на краях для смены паттерна
            current_pos = getattr(self.current_game_state, "paddle_position", None)
            if current_pos and hasattr(current_pos, "x"):
                return self.screen_width - 70 if current_pos.x < screen_center else 70
            return 70

        if strategy == "predictive_targeting":
            # Агрессивное прицеливание в дальние кубики
            target_brick = self._find_most_distant_brick()
            if target_brick:
                landing_x = self._predict_exact_landing_position()
                brick_center_x = (
                    getattr(target_brick, "x", 0)
                    + getattr(target_brick, "width", 60) / 2
                )
                offset_direction = 1 if brick_center_x > landing_x else -1
                return int(optimal_position + offset_direction * 30)

        return optimal_position

    def _find_most_distant_brick(self) -> Optional[Any]:
        """Находит самый дальний по Y кубик от платформы."""
        if not self.current_game_state or not self.current_game_state.remaining_bricks:
            return None

        bricks = self.current_game_state.remaining_bricks
        paddle_y = self.current_game_state.paddle_position.y

        most_distant_brick = None
        max_distance = -1.0

        for brick in bricks:
            brick_y = getattr(brick, "y", 0)
            distance = abs(paddle_y - brick_y)
            if distance > max_distance:
                max_distance = distance
                most_distant_brick = brick

        return most_distant_brick

    def _update_loop_tracking(
        self,
        movement: int,
        current_x: int,
        optimal_x: int,
    ) -> None:
        """Обновляет данные отслеживания зацикливания."""
        # История движений
        self.loop_prevention_system["movement_history"].append(movement)
        if len(self.loop_prevention_system["movement_history"]) > 10:
            self.loop_prevention_system["movement_history"] = (
                self.loop_prevention_system["movement_history"][-10:]
            )

        # История позиций
        self.loop_prevention_system["position_history"].append(current_x)
        if len(self.loop_prevention_system["position_history"]) > 20:
            self.loop_prevention_system["position_history"] = (
                self.loop_prevention_system["position_history"][-10:]
            )

        # История траекторий
        if self.current_game_state:
            import time

            trajectory_info = {
                "ball_x": self.current_game_state.ball_position.x,
                "ball_y": self.current_game_state.ball_position.y,
                "optimal_x": optimal_x,
                "timestamp": time.time(),
            }
            self.loop_prevention_system["trajectory_history"].append(trajectory_info)
            if len(self.loop_prevention_system["trajectory_history"]) > LOOP_TRAJECTORY_HISTORY_SIZE:
                self.loop_prevention_system["trajectory_history"] = (
                    self.loop_prevention_system["trajectory_history"][-LOOP_TRAJECTORY_HISTORY_SIZE:]
                )
