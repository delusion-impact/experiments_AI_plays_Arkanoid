"""
Модуль для движения платформы в AIPlayer.
Содержит методы расчета скорости, выполнения движения и отслеживания плавности.
"""

import random
import time

from .ai_player_protocol import AIPlayerProtocol

# Константы для адаптивного движения платформы
PADDLE_MIN_SPEED: int = 42
PADDLE_MAX_SPEED: int = 75
BALL_SPEED_MULTIPLIER: float = 3.0
MIN_DISTANCE_THRESHOLD: int = 2
MIN_DISTANCE_THRESHOLD_CRITICAL: int = 0
TIME_CRITICAL_LEVEL1: int = 20
TIME_CRITICAL_LEVEL2: int = 40
TIME_CRITICAL_LEVEL3: int = 80
DISTANCE_LEVEL1: int = 150
DISTANCE_LEVEL2: int = 100
DISTANCE_LEVEL3: int = 50
DISTANCE_VARIATION_THRESHOLD: int = 20
SPEED_RATIO_BASE: float = 5.0
SPEED_MULTIPLIER_BASE: float = 0.7
SPEED_MULTIPLIER_RATIO: float = 0.6


class AIPlayerMovementMixin(AIPlayerProtocol):
    """
    Миксин для методов движения платформы.
    Добавляет методы расчета скорости, выполнения движения и отслеживания плавности.
    """

    def calculate_adaptive_paddle_speed(
        self, current_x: int, optimal_x: int, ball_speed: int
    ) -> int:
        """
        Рассчитывает адаптивную скорость платформы на основе физики игры.
        """
        base_paddle_speed = max(
            PADDLE_MIN_SPEED,
            min(int(ball_speed * BALL_SPEED_MULTIPLIER), PADDLE_MAX_SPEED),
        )
        min_speed = PADDLE_MIN_SPEED
        max_speed = PADDLE_MAX_SPEED

        if not self.current_game_state:
            return base_paddle_speed

        distance_to_optimal = abs(optimal_x - current_x)

        # ✅ ИСПРАВЛЕНИЕ ПЕРЕСТРЕЛА ЦЕЛИ
        # Если осталось меньше или равно максимальной скорости - прыгаем точно на цель
        if distance_to_optimal <= PADDLE_MAX_SPEED:
            # Точное позиционирование без перелета
            delta = optimal_x - current_x
            return delta

        # ✅ КРИТИЧЕСКАЯ ЗОНА: Мяч близко к платформе
        if self.is_ball_moving_towards_paddle() and self.current_game_state:
            ball_y = self.current_game_state.ball_position.y
            paddle_y = self.current_game_state.paddle_position.y
            ball_vel_y = self.current_game_state.ball_velocity.y

            # Рассчитываем оставшееся время до столкновения
            time_to_impact = (paddle_y - ball_y) / ball_vel_y if ball_vel_y > 0 else 999

            # ✅ РЕЖИМ ЭКСТРЕННОГО ДВИЖЕНИЯ: меньше 12 кадров до падения
            if time_to_impact < 12:
                # ✅ ИСПРАВЛЕНО: В экстренном режиме тоже не перелетаем цель
                distance = abs(optimal_x - current_x)
                if distance <= PADDLE_MAX_SPEED:
                    # Точное позиционирование даже в экстренном режиме
                    return optimal_x - current_x
                else:
                    # Полностью отключаем ВСЕ ограничения, пороги и сглаживание
                    # Движемся на максимальной скорости прямо к цели
                    return PADDLE_MAX_SPEED if optimal_x > current_x else -PADDLE_MAX_SPEED

            # ✅ ЗОНА ВЫСОКОГО ПРИОРИТЕТА: меньше 30 кадров
            elif time_to_impact < 30:
                # НИКАКОГО ПОРОГА ОСТАНОВКИ. Движемся пока не доедем точно.
                threshold = 0
            else:
                # Обычный режим
                threshold = MIN_DISTANCE_THRESHOLD
        else:
            threshold = MIN_DISTANCE_THRESHOLD

        if distance_to_optimal <= threshold:
            return min_speed

        time_to_meeting: float = 0.0
        if self.is_ball_moving_towards_paddle() and self.current_game_state:
            game_state = self.current_game_state
            ball_y = game_state.ball_position.y
            paddle_y = game_state.paddle_position.y
            ball_vel_y = game_state.ball_velocity.y

            if ball_vel_y > 0:
                distance_y = paddle_y - ball_y
                if distance_y > 0:
                    time_to_meeting = distance_y / ball_vel_y
                    time_to_meeting = max(0.0, time_to_meeting)

        required_speed: float = float(base_paddle_speed)

        if time_to_meeting > 0 and time_to_meeting != float("inf"):
            # ✅ КРИТИЧЕСКИЙ РЕЖИМ: меньше 15 кадров до падения мяча
            if time_to_meeting < 15:
                if self.current_game_state:
                    # ✅ В экстренном режиме движемся ПРЯМО ПОД МЯЧ
                    # Забываем про идеальные углы, прицеливание и стратегии
                    # Единственная цель - не пропустить мяч
                    ball_x = self.current_game_state.ball_position.x
                    emergency_target = self._clamp_paddle_position(int(ball_x))

                    distance_to_ball = abs(emergency_target - current_x)

                    self._logger.warning(
                        f"[EMERGENCY MODE] Осталось {time_to_meeting:.1f} кадров до падения! "
                        f"Целевая позиция {optimal_x:.0f}px, актуальная позиция мяча {ball_x:.0f}px, "
                        f"дистанция до мяча {distance_to_ball:.0f}px. Движемся прямо под мяч!"
                    )

                    # Максимальная возможная скорость, никаких ограничений
                    return (
                        PADDLE_MAX_SPEED
                        if emergency_target > current_x
                        else -PADDLE_MAX_SPEED
                    )

            elif time_to_meeting <= TIME_CRITICAL_LEVEL1:
                required_speed = max(
                    float(base_paddle_speed * 2.5),
                    float(distance_to_optimal) / max(time_to_meeting * 0.5, 1),
                )
            elif time_to_meeting <= TIME_CRITICAL_LEVEL2:
                required_speed = max(
                    float(base_paddle_speed * 2.0),
                    float(distance_to_optimal) / max(time_to_meeting * 0.6, 1),
                )
            elif time_to_meeting <= TIME_CRITICAL_LEVEL3:
                required_speed = max(
                    float(base_paddle_speed * 1.5),
                    float(distance_to_optimal) / max(time_to_meeting * 0.8, 1),
                )
            else:
                required_speed = max(float(min_speed), float(base_paddle_speed * 1.0))
        else:
            # ✅ ИСПРАВЛЕНО: Убрано искусственное ограничение скорости
            required_speed = base_paddle_speed

        speed_ratio = float(ball_speed) / SPEED_RATIO_BASE
        speed_multiplier = SPEED_MULTIPLIER_BASE + speed_ratio * SPEED_MULTIPLIER_RATIO
        required_speed *= speed_multiplier

        # ✅ В КРИТИЧЕСКОЙ ЗОНЕ ОТКЛЮЧАЕМ ВСЕ ОГРАНИЧЕНИЯ СКОРОСТИ
        if time_to_meeting > 0 and time_to_meeting < 12:
            # Экстренный режим: максимальная скорость без каких либо множителей
            required_speed = PADDLE_MAX_SPEED
        else:
            # Обычный режим с множителями
            if distance_to_optimal > DISTANCE_LEVEL1:
                required_speed *= 1.4
            elif distance_to_optimal > DISTANCE_LEVEL2:
                required_speed *= 1.2
            elif distance_to_optimal > DISTANCE_LEVEL3:
                required_speed *= 1.1

            if (
                distance_to_optimal > time_to_meeting * ball_speed * 0.8
                and time_to_meeting > 0
            ):
                # Динамический множитель скорости при критической нехватке времени
                needed_speed_ratio = distance_to_optimal / (
                    time_to_meeting * ball_speed * 0.8
                )
                dynamic_multiplier = 1.0 + min(0.5, (needed_speed_ratio - 1.0) * 0.7)
                required_speed *= dynamic_multiplier

            required_speed = max(min_speed, min(max_speed, required_speed))

        if distance_to_optimal > 20:
            variation = random.uniform(0.97, 1.03)
            required_speed *= variation

        return int(required_speed)

    def _reevaluate_after_bounce(self) -> None:
        """Переоценивает ситуацию после отбития мяча."""
        if not self.current_game_state:
            return

        target_brick = self.target_selector.find_best_target_brick(
            self.current_game_state,
            self.current_game_state.paddle_position.y,
            self.current_game_state.ball_position.x,
        )
        if target_brick:
            self.targeting_system.target_brick = target_brick
            landing_x = self._predict_exact_landing_position()
            new_offset = self.position_calculator.calculate_optimal_offset(
                landing_x, target_brick, self.current_game_state
            )
            self.targeting_system.optimal_offset = new_offset

        self.loop_prevention_system["movement_history"] = []
        self.loop_prevention_system["position_history"] = []

        self.smoothness_system["recent_movements"] = []
        self.smoothness_system["movement_changes"] = []
        self.smoothness_system["smoothness_penalty"] = 0.0

        self.separation_zone_tracker.ball_entered_separation_zone = False
        self.separation_zone_tracker.target_position_set = False
        self.separation_zone_tracker.target_position = None
        self.separation_zone_tracker.paddle_moved_after_set = False
        self.separation_zone_tracker.paddle_reached_target = False
        self.separation_zone_tracker.last_movement_frame = 0

    def _update_loop_tracking(
        self, movement: int, current_x: int, optimal_x: int
    ) -> None:
        """Обновляет данные отслеживания зацикливания."""
        self.loop_prevention_system["movement_history"].append(movement)
        if len(self.loop_prevention_system["movement_history"]) > 20:
            self.loop_prevention_system["movement_history"] = (
                self.loop_prevention_system["movement_history"][-20:]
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
