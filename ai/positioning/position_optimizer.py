"""
Актуальная реализация PositionOptimizer
Перенесено из ai/obsolete/ согласно плану постепенного рефакторинга ЭТАП 1
Полная обратная совместимость интерфейса сохранена
"""

from typing import Any


class PositionOptimizer:
    """
    Оптимизатор позиционирования платформы
    Отвечает за расчёт оптимального положения и движения платформы
    Интерфейс полностью совместим с устаревшей версией из obsolete
    """

    def __init__(self, screen_width: int, screen_height: int):
        """
        Конструктор класса
        :param screen_width: Ширина экрана игры
        :param screen_height: Высота экрана игры
        """
        self.screen_width = screen_width
        self.screen_height = screen_height

    def calculate_optimal_position(self, landing_x: float, game_state: Any) -> float:
        """
        Рассчитывает оптимальную позицию платформы на основе предсказанной точки приземления
        :param landing_x: Предсказанная X координата приземления мяча
        :param game_state: Текущее состояние игры
        :return: Оптимальная X координата платформы
        """
        return landing_x

    def optimize_position(
        self, landing_x: float, game_state: Any, *args, **kwargs
    ) -> float:
        """
        Алиас обратной совместимости для calculate_optimal_position
        Метод вызывается из старых участков кода
        Принимает любые дополнительные аргументы для совместимости
        """
        return self.calculate_optimal_position(landing_x, game_state)

    def calculate_paddle_movement(
        self, current_x: float, target_x: float, paddle_speed: int
    ) -> int:
        """
        Рассчитывает направление и скорость движения платформы к целевой позиции
        :param current_x: Текущая X координата платформы
        :param target_x: Целевая X координата платформы
        :param paddle_speed: Максимальная скорость движения платформы
        :return: Значение скорости движения (отрицательное - влево, положительное - вправо, 0 - не двигаться)
        """
        diff = target_x - current_x
        abs_diff = abs(diff)
        
        # ✅ ИСПРАВЛЕНИЕ ОШИБКИ ПЕРЕСТРЕЛА ЦЕЛИ
        # Если осталось меньше или равно максимальной скорости - прыгаем точно на цель
        if abs_diff <= paddle_speed:
            return int(diff)
            
        return paddle_speed if diff > 0 else -paddle_speed

    def get_target_position(self, *args, **kwargs) -> float:
        """
        Метод обратной совместимости для получения целевой позиции
        :return: Целевая координата
        """
        return args[0] if args else self.screen_width / 2

    def adjust_position_for_boundaries(
        self, position: float, paddle_width: int, boundary_offset: int = 5
    ) -> float:
        """
        Корректирует позицию платформы с учётом границ экрана
        :param position: Рассчитанная позиция
        :param paddle_width: Ширина платформы
        :param boundary_offset: Отступ от границ экрана
        :return: Скорректированная позиция
        """
        min_x = paddle_width // 2 + boundary_offset
        max_x = self.screen_width - paddle_width // 2 - boundary_offset
        return max(min_x, min(max_x, position))


__all__ = ["PositionOptimizer"]
