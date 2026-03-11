"""
Fallback и логика предотвращения зацикливания для движения платформы.

Содержит методы:
- _handle_lost_ball
- _fallback_movement
- _detect_loop_pattern / _change_strategy_if_looping / _apply_alternative_strategy
"""

import time
from typing import Optional, Dict, Any


class PaddleMovementFallbackMixin:
    """
    Миксин для fallback-движения и анти-луп логики.
    """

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
