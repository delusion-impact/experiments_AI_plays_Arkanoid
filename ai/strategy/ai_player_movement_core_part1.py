"""
Миксин AIPlayerMovementCorePart1Mixin
Перенесено из ai/obsolete/ согласно плану постепенного рефакторинга ЭТАП 2
Содержит базовую логику ядра движения платформы
Полная обратная совместимость интерфейса сохранена
"""

from typing import Optional


class AIPlayerMovementCorePart1Mixin:
    """
    Часть 1 ядра логики движения платформы AIPlayer
    Содержит базовые методы расчёта движения и применения стратегий
    """

    def _apply_movement_strategy_part1(
        self, current_x: int, optimal_x: int, paddle_speed: int
    ) -> Optional[int]:
        """
        Первая часть применения стратегии движения
        Отвечает за начальную валидацию и ПРАВИЛО 3:
        Если расстояние до цели меньше 2 пикселей - не двигаться совсем
        (увеличено с 1.0 до 2.0 для подавления субпиксельного джиттера)

        :param current_x: Текущая позиция платформы
        :param optimal_x: Целевая позиция платформы
        :param paddle_speed: Максимальная скорость движения
        :return: Значение движения или None если нужно продолжить обработку
        """
        diff = optimal_x - current_x

        # ПРАВИЛО 3: Абсолютная стабильность у цели с deadband 2px
        if abs(diff) < 2.0:
            return 0

        # Если разница меньше скорости - двигаемся ровно на 1 пиксель
        if abs(diff) < paddle_speed:
            return 1 if diff > 0 else -1

        return None

    def _apply_movement_strategy_part2(
        self,
        current_x: int,
        optimal_x: int,
        paddle_speed: int,
        ball_y: float,
        ball_vel_y: float,
        separation_zone_start: int,
        paddle_zone_start: int,
        paddle_y: float,
        ball_lost: bool,
        in_separation_zone: bool,
        start_time_monitor: Optional[float] = None,
    ) -> Optional[int]:
        """
        Вторая часть применения стратегии движения
        Отвечает за ПРАВИЛО 4: Зона разделения и безопасное движение

        :return: Значение движения или None если нужно продолжить обработку
        """
        diff = optimal_x - current_x

        # В зоне разделения двигаемся на полную скорость без ограничений
        if in_separation_zone:
            movement = paddle_speed if diff > 0 else -paddle_speed
            if self._should_log_debug():
                self._logger.debug(
                    f"[MOVEMENT] Зона разделения, полная скорость: "
                    f"current={current_x:.0f}, target={optimal_x:.0f}, movement={movement}"
                )
            return movement

        return None

    def _apply_movement_strategy_part3(
        self,
        current_x: int,
        optimal_x: int,
        paddle_speed: int,
        ball_lost: bool,
        start_time_monitor: Optional[float] = None,
    ) -> int:
        """
        Третья часть применения стратегии движения
        Отвечает за стандартное движение и ПРАВИЛО 5

        :return: Финальное значение движения платформы
        """
        diff = optimal_x - current_x

        # Стандартное движение на максимальной скорости
        movement = paddle_speed if diff > 0 else -paddle_speed

        if self.performance_monitor and start_time_monitor is not None:
            self.performance_monitor.record_calculation_time(
                "movement_strategy", start_time_monitor
            )

        return movement

    def _validate_movement_conditions(self) -> bool:
        """
        Проверяет допустимость выполнения расчёта движения
        :return: True если расчёт можно выполнять
        """
        if not self.current_game_state:
            return False

        if not self.is_active:
            return False

        return True

    def _execute_movement_strategy(self, optimal_position: float) -> int:
        """
        Основной метод исполнения стратегии движения
        Координирует вызов всех частей логики

        :param optimal_position: Рассчитанная оптимальная позиция
        :return: Итоговое значение движения платформы
        """
        if not self._validate_movement_conditions():
            return 0

        current_x = int(self.current_game_state.paddle_position.x)
        optimal_x = int(optimal_position)
        paddle_speed = self.get_adjusted_paddle_speed(self.config.paddle.speed)

        return self._apply_movement_strategy(
            current_x, optimal_x, paddle_speed
        )


__all__ = ["AIPlayerMovementCorePart1Mixin"]
