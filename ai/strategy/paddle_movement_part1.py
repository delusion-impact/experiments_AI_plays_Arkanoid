"""
Модуль для стратегии движения платформы.

Содержит класс PaddleMovementStrategy с разделенной логикой движения платформы.
"""

import time
from typing import Optional, Dict, Any

from ..game_state import GameState, Point
from ..config import AIConfig
from ..position_optimizer import PositionOptimizer
from ..learning_system import LearningSystem
from .zone_handler import ZoneHandler
from .target_tracker import TargetTracker


class PaddleMovementStrategy:
    """Класс для стратегии движения платформы с разделенной логикой."""

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        paddle_width: int,
        config: AIConfig,
        position_optimizer: PositionOptimizer,
        learning_system: LearningSystem,
        zone_handler: ZoneHandler,
        target_tracker: TargetTracker,
        get_optimal_paddle_position_func: Any,  # Функция для получения оптимальной позиции
        loop_prevention_system: Dict[str, Any],
        smoothness_system: Dict[str, Any],
        separation_zone_tracker: Any,
        logger: Any,
        log_paddle_movement_func: Any,
        should_log_debug_func: Any,
        trajectory_predictor: Any = None,  # ✅ ДОБАВЛЕНО: Для доступа к предсказанию траектории
        predict_exact_landing_position_func: Any = None,  # ✅ ДОБАВЛЕНО: Функция для предсказания позиции приземления
        current_game_state: Optional[GameState] = None,
    ):
        """
        Инициализация PaddleMovementStrategy.

        Args:
            screen_width: Ширина экрана
            screen_height: Высота экрана
            paddle_width: Ширина платформы
            config: Конфигурация AI
            position_optimizer: Оптимизатор позиции
            learning_system: Система обучения
            zone_handler: Обработчик зон
            target_tracker: Трекер целей
            get_optimal_paddle_position_func: Функция для получения оптимальной позиции
            loop_prevention_system: Система предотвращения зацикливания
            smoothness_system: Система плавности движения
            separation_zone_tracker: Трекер зоны разделения
            logger: Логгер
            log_paddle_movement_func: Функция логирования движения
            should_log_debug_func: Функция проверки необходимости логирования
            current_game_state: Текущее состояние игры
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.paddle_width = paddle_width
        self.config = config
        self.position_optimizer = position_optimizer
        self.learning_system = learning_system
        self.zone_handler = zone_handler
        self.target_tracker = target_tracker
        self.get_optimal_paddle_position = get_optimal_paddle_position_func
        self.loop_prevention_system = loop_prevention_system
        self.smoothness_system = smoothness_system
        self.separation_zone_tracker = separation_zone_tracker
        self._logger = logger
        self._log_paddle_movement = log_paddle_movement_func
        self._should_log_debug = should_log_debug_func
        self.trajectory_predictor = (
            trajectory_predictor  # ✅ ДОБАВЛЕНО: Для доступа к предсказанию траектории
        )
        self._predict_exact_landing_position = predict_exact_landing_position_func  # ✅ ДОБАВЛЕНО: Функция для предсказания позиции приземления
        self.current_game_state = current_game_state

        # КРИТИЧНО: Отслеживание предыдущей позиции и скорости мяча для обнаружения отскоков от блоков
        self._last_ball_position = None
        self._last_ball_velocity = None

    def _get_adaptive_early_zone_start(
        self, ball_speed: float, separation_zone_start: int
    ) -> int:
        """
        ✅ АДАПТИВНОЕ РАННЕЕ ПРЕДСКАЗАНИЕ: Возвращает начало ранней зоны в зависимости от скорости мяча.

        Разные пороги для разных скоростей:
        - Высокие скорости (>= 25): -200px (больше времени на движение)
        - Средние скорости (15-24): -100px (умеренное раннее предсказание)
        - Низкие скорости (< 15): -50px (меньше риск неточного предсказания)

        Args:
            ball_speed: Скорость мяча (абсолютное значение)
            separation_zone_start: Начало зоны разделения

        Returns:
            Начало ранней зоны
        """
        if ball_speed >= 25:
            # Высокие скорости: больше времени на движение
            return separation_zone_start - 200
        elif ball_speed >= 15:
            # Средние скорости: умеренное раннее предсказание
            return separation_zone_start - 100
        else:
            # Низкие скорости: минимальное раннее предсказание
            # (меньше риск неточного предсказания на большом расстоянии)
            return separation_zone_start - 50

    def _detect_brick_bounce(self) -> bool:
        """
        ✅ НОВАЯ ФУНКЦИЯ: Обнаруживает отскок от блока с высокой чувствительностью.
        Возвращает True если обнаружен отскок (вниз->вверх или резкое изменение).
        """
        if (
            not self.current_game_state
            or not self._last_ball_position
            or not self._last_ball_velocity
        ):
            return False

        ball_x = self.current_game_state.ball_position.x
        ball_y = self.current_game_state.ball_position.y
        ball_vel_y = self.current_game_state.ball_velocity.y
        current_vel_x = (
            self.current_game_state.ball_velocity.x
            if hasattr(self.current_game_state, "ball_velocity")
            else 0
        )

        last_ball_x = self._last_ball_position.x
        last_ball_y = self._last_ball_position.y
        last_vel_y = self._last_ball_velocity.y

        # Не анализируем, если мяч слишком близко к верхней границе
        if ball_y < 30:
            return False

        # ✅ УСЛОВИЕ 1: Изменение направления velocity (вниз -> вверх)
        # Это самый надежный признак отскока от блока/стены
        if last_vel_y > 0.5 and ball_vel_y < -1:
            self._logger.debug(
                f"[BOUNCE DETECT] Условие 1: direction change "
                f"({last_vel_y:.1f} -> {ball_vel_y:.1f})"
            )
            return True

        # ✅ УСЛОВИЕ 2: Резкое изменение Y скорости (больше, чем гравитация ~0.5)
        vel_y_change = abs(ball_vel_y - last_vel_y)
        if vel_y_change > 6:  # Пороговое значение выше гравитации
            self._logger.debug(
                f"[BOUNCE DETECT] Условие 2: vel_y change {vel_y_change:.1f} > 6"
            )
            return True

        # ✅ УСЛОВИЕ 3: Резкое изменение позиции X при движении вниз
        x_change = abs(ball_x - last_ball_x)
        y_change = ball_y - last_ball_y
        if x_change > 15 and y_change < -3 and last_vel_y > 0 and ball_vel_y < 0:
            self._logger.debug(
                f"[BOUNCE DETECT] Условие 3: x_change={x_change:.1f}, "
                f"y_change={y_change:.1f}, direction reverse"
            )
            return True

        # ✅ УСЛОВИЕ 4: Сочетание резких X и Y изменений (мяч отскочил от блока в углу)
        if x_change > 12 and abs(y_change) > 8 and last_vel_y > 1 and ball_vel_y < -1:
            self._logger.debug(
                f"[BOUNCE DETECT] Условие 4: combined x_change={x_change:.1f}, "
                f"y_change={y_change:.1f}"
            )
            return True

        return False

    def move_paddle_towards(self, current_x: int, paddle_speed: int) -> int:
        """
        Двигает платформу к оптимальной позиции с предотвращением зацикливания.

        Args:
            current_x: Текущая X-координата платформы
            paddle_speed: Базовая скорость движения платформы

        Returns:
            Смещение платформы (-1, 0, 1)
        """
        # КРИТИЧНО: Валидация входных параметров
        current_x = self._clamp_paddle_position(current_x)

        # ТЕСТ: Логируем каждый вызов для диагностики
        self._logger.debug(
            f"[MOVE_PADDLE_CALL] move_paddle_towards вызван: current_x={current_x}, paddle_speed={paddle_speed}"
        )
