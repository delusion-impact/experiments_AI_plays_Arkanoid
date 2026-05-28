"""
Модуль стратегии движения платформы (Фасад).

Этот модуль предоставляет класс PaddleMovementStrategy, который собирает
функциональность из миксинов для обратной совместимости.

Основная реализация методов распределена по модулям:
- paddle_movement_core.py: базовые методы
- paddle_movement_adaptive.py: адаптивная логика
- paddle_movement_fallback.py: fallback и анти-луп
- paddle_movement_validation.py: валидация и сглаживание
"""

from typing import Any, Dict, Optional

from ..config import AIConfig
from ..game_state import GameState, Point


# Временно используем старый рабочий класс PositionOptimizer из obsolete
# После полного завершения рефакторинга этот импорт будет исправлен
# Временный класс для обратной совместимости пока не исправят все ссылки
class PositionOptimizer:
    pass


# Система обучения удалена
LearningSystem = Any
from .paddle_movement_adaptive import PaddleMovementAdaptiveMixin

# Импортируем миксины
from .paddle_movement_core import PaddleMovementStrategyBase
from .paddle_movement_fallback import PaddleMovementFallbackMixin
from .paddle_movement_validation import PaddleMovementValidationMixin
from ..ai_player_loop_prevention import AIPlayerLoopPreventionMixin
from .target_tracker import TargetTracker
from .zone_handler import ZoneHandler


class PaddleMovementStrategy(
    PaddleMovementStrategyBase,
    AIPlayerLoopPreventionMixin,
    PaddleMovementFallbackMixin,
    PaddleMovementValidationMixin,
    PaddleMovementAdaptiveMixin,
):
    """
    Класс стратегии движения платформы.

    Наследует функциональность от миксинов:
    - _CoreStrategy: базовые методы и конструктор
    - PaddleMovementFallbackMixin: fallback и анти-луп логика
    - PaddleMovementValidationMixin: валидация и сглаживание
    - PaddleMovementAdaptiveMixin: адаптивная логика

    Публичный API:
    - move_paddle_towards(current_x, paddle_speed) -> int
    """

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
        get_optimal_paddle_position_func: Any,
        loop_prevention_system: Dict[str, Any],
        smoothness_system: Dict[str, Any],
        separation_zone_tracker: Any,
        logger: Any,
        log_paddle_movement_func: Any,
        should_log_debug_func: Any,
        trajectory_predictor: Any = None,
        predict_exact_landing_position_func: Any = None,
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
            trajectory_predictor: Предсказатель траектории
            predict_exact_landing_position_func: Функция предсказания позиции приземления
            current_game_state: Текущее состояние игры
        """
        # Вызываем конструктор базового класса (содержит все поля)
        PaddleMovementStrategyBase.__init__(
            self,
            screen_width=screen_width,
            screen_height=screen_height,
            paddle_width=paddle_width,
            config=config,
            position_optimizer=position_optimizer,
            learning_system=learning_system,
            zone_handler=zone_handler,
            target_tracker=target_tracker,
            get_optimal_paddle_position_func=get_optimal_paddle_position_func,
            loop_prevention_system=loop_prevention_system,
            smoothness_system=smoothness_system,
            separation_zone_tracker=separation_zone_tracker,
            logger=logger,
            log_paddle_movement_func=log_paddle_movement_func,
            should_log_debug_func=should_log_debug_func,
            trajectory_predictor=trajectory_predictor,
            predict_exact_landing_position_func=predict_exact_landing_position_func,
            current_game_state=current_game_state,
        )
        
        # Инициализируем все миксины
        AIPlayerLoopPreventionMixin.__init__(self)
        PaddleMovementFallbackMixin.__init__(self)
        PaddleMovementValidationMixin.__init__(self)
        PaddleMovementAdaptiveMixin.__init__(self)

    def move_paddle_towards(self, current_x: int, paddle_speed: int) -> int:
        import time as _pdt
        _pdt0 = _pdt.time()
        """
        Двигает платформу к оптимальной позиции.

        Основная логика перенесена в миксины.
        Этот метод обеспечивает обратную совместимость.

        Args:
            current_x: Текущая X-координата платформы
            paddle_speed: Базовая скорость движения платформы

        Returns:
            Смещение платформы (-1, 0, 1)
        """
        # Валидация входных параметров
        current_x = self._clamp_paddle_position(current_x)

        self._logger.debug(
            f"[MOVE_PADDLE_CALL] move_paddle_towards вызван: current_x={current_x}, paddle_speed={paddle_speed}"
        )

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
            _pdt1 = _pdt.time()
            ball_y = self.current_game_state.ball_position.y
            ball_vel_y = (
                self.current_game_state.ball_velocity.y
                if hasattr(self.current_game_state, "ball_velocity")
                else 0
            )
            self._logger.debug(
                f"[MOVE_PADDLE_CALL] ball_y={ball_y:.1f}, ball_vel_y={ball_vel_y:.1f}"
            )

            # Инициализируем отслеживание в первый раз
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

            # НЕМЕДЛЕННАЯ проверка отскоков
            brick_bounce_detected = self._detect_brick_bounce()
            if brick_bounce_detected:
                self._logger.debug(
                    "[IMMEDIATE BOUNCE] Отскок обнаружен НЕМЕДЛЕННО в начале!"
                )
                self.target_tracker.on_ball_bounce(self._logger)
                _elapsed = (_pdt.time() - _pdt0) * 1000
                if _elapsed > 100:
                    print(f"[TIMING] move_paddle_towards: early_bounce {_elapsed:.1f}ms")
                return self._validate_movement(0)

            # Обновляем отслеживание для СЛЕДУЮЩЕГО кадра
            if self.current_game_state:
                ball_x = self.current_game_state.ball_position.x
                current_vel_x = (
                    self.current_game_state.ball_velocity.x
                    if hasattr(self.current_game_state, "ball_velocity")
                    else 0
                )
                self._last_ball_position = Point(ball_x, ball_y)
                self._last_ball_velocity = Point(current_vel_x, ball_vel_y)

            # Проверяем отскок от верхней границы
            last_vel_y = self.separation_zone_tracker.last_ball_vel_y
            if last_vel_y is not None and last_vel_y > 0 and ball_vel_y < 0:
                self._logger.debug(
                    f"[EARLY BOUNCE DETECTION] Мяч отскочил от верхней границы!"
                )
                self.target_tracker.on_ball_bounce(self._logger)
                self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
                self.separation_zone_tracker.ball_moving_downward_last_frame = False

                zones = self.zone_handler.calculate_zones()
                emergency_result = self._set_new_target(
                    current_x, paddle_speed, ball_y, ball_vel_y, zones
                )
                if emergency_result is not None:
                    return self._validate_movement(emergency_result)

                center_movement = self._proactive_center_movement(current_x, ball_y)
                if center_movement != 0:
                    return self._validate_movement(center_movement)

                return self._validate_movement(0)

            # Проверяем отскоки от блоков
            if brick_bounce_detected:
                self._logger.debug(f"[BRICK BOUNCE RECOVERY] Мяч отскочил от блока!")
                self.target_tracker.on_ball_bounce(self._logger)
                self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
                self.separation_zone_tracker.ball_moving_downward_last_frame = (
                    ball_vel_y > 0
                )

                zones = self.zone_handler.calculate_zones()
                emergency_result = self._set_new_target(
                    current_x, paddle_speed, ball_y, ball_vel_y, zones
                )
                if emergency_result is not None:
                    return self._validate_movement(emergency_result)

                center_movement = self._proactive_center_movement(current_x, ball_y)
                if center_movement != 0:
                    return self._validate_movement(center_movement)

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
                    target_position = self.zone_handler.handle_bricks_zone(
                        ball_y, self.current_game_state
                    )
                    direction = self.calculate_movement_direction(current_x, target_position)
                    return self._validate_movement(direction)

            # Обработка потерянного мяча
            lost_ball_result = self._handle_lost_ball(ball_y, current_x)
            if lost_ball_result is not None:
                _elapsed = (_pdt.time() - _pdt0) * 1000
                if _elapsed > 100:
                    print(f"[TIMING] move_paddle_towards: _handle_lost_ball {_elapsed:.1f}ms")
                return self._validate_movement(lost_ball_result)

            # Обработка зоны разделения
            _sep_t0 = _pdt.time()
            separation_target = self.zone_handler.handle_separation_zone(
                ball_y, ball_vel_y, zones, self.current_game_state
            )
            if separation_target is not None:
                _elapsed = (_pdt.time() - _pdt0) * 1000
                if _elapsed > 100:
                    _sep_ms = (_pdt.time() - _sep_t0) * 1000
                    print(f"[TIMING] move_paddle_towards: handle_separation_zone {_elapsed:.1f}ms (sep={_sep_ms:.1f})")
                direction = self.calculate_movement_direction(current_x, separation_target)
                return self._validate_movement(direction)

            # DEBUG: Логируем информацию о зоне разделения
            in_sep_zone = (
                zones["separation_zone_start"] <= ball_y < zones["paddle_zone_start"]
            )
            self._logger.debug(
                f"[ZONES DEBUG] ball_y={ball_y:.1f}, ball_vel_y={ball_vel_y:.1f}, "
                f"sep_start={zones['separation_zone_start']:.1f}, paddle_start={zones['paddle_zone_start']:.1f}, "
                f"in_zone={in_sep_zone}, target_set={self.separation_zone_tracker.target_position_set}"
            )

            # [ANTI-LOOP FIX]
            # Зацикливание чаще всего возникает именно в fixed_target/new_target ветках
            # (когда осталось мало блоков), а не в normal_movement.
            # Проверяем анти-луп до обработки этих веток на каждом кадре.
            self._change_strategy_if_looping()

            # Фиксация целевой позиции
            _pdt_fixed = _pdt.time()
            fixed_target_result = self._handle_fixed_target(
                current_x, paddle_speed, ball_y, ball_vel_y, zones
            )
            _pdt_after_fixed = _pdt.time()
            if fixed_target_result is not None:
                _elapsed = (_pdt_after_fixed - _pdt0) * 1000
                if _elapsed > 100:
                    print(f"[TIMING] move_paddle_towards: _handle_fixed_target {_elapsed:.1f}ms (fixed={(_pdt_after_fixed-_pdt_fixed)*1000:.1f})")
                return self._validate_movement(fixed_target_result)

            # Установка новой цели
            _pdt_new = _pdt.time()
            new_target_result = self._set_new_target(
                current_x, paddle_speed, ball_y, ball_vel_y, zones
            )
            _pdt_after_new = _pdt.time()
            if new_target_result is not None:
                _elapsed = (_pdt_after_new - _pdt0) * 1000
                if _elapsed > 100:
                    print(f"[TIMING] move_paddle_towards: _set_new_target {_elapsed:.1f}ms (new_t={(_pdt_after_new-_pdt_new)*1000:.1f})")
                return self._validate_movement(new_target_result)

            # Обычная логика движения
            _pdt_normal0 = _pdt.time()
            _normal_result = self._handle_normal_movement(current_x, paddle_speed)
            _elapsed = (_pdt.time() - _pdt0) * 1000
            if _elapsed > 100:
                print(f"[TIMING] move_paddle_towards: _handle_normal_movement {_elapsed:.1f}ms (normal={(_pdt.time()-_pdt_normal0)*1000:.1f})")
            return self._validate_movement(_normal_result)

        except Exception as e:
            self._logger.error(f"Ошибка при движении платформы: {e}", exc_info=True)
            return self._validate_movement(
                self._fallback_movement(current_x, paddle_speed)
            )

    def calculate_movement_direction(self, current_x: int, target_x: int) -> int:
        """
        Рассчитывает направление движения к целевой позиции.
        
        Args:
            current_x: Текущая позиция платформы
            target_x: Целевая позиция
            
        Returns:
            Направление движения: -1 (влево), 0 (остаться), 1 (вправо)
        """
        if abs(target_x - current_x) < 2:
            return 0
        return 1 if target_x > current_x else -1

    def _handle_normal_movement(self, current_x: int, paddle_speed: int) -> int:
        """
        Обычное движение платформы к оптимальной позиции.

        Args:
            current_x: Текущая X-координата платформы
            paddle_speed: Скорость движения платформы

        Returns:
            Смещение платформы (-1, 0, 1)
        """
        # ✅ Emergency loop exit в _handle_normal_movement — последняя линия защиты
        emergency_loop_exit = self.loop_prevention_system.get("emergency_loop_exit", False)
        emergency_enabled = True
        if hasattr(self, '_get_setting'):
            emergency_enabled = self._get_setting("emergency_loop_exit_enabled")
        if emergency_loop_exit and emergency_enabled:
            if hasattr(self, '_process_emergency_exit'):
                return self._process_emergency_exit(current_x)

        optimal_x = self.get_optimal_paddle_position()

        if optimal_x is None:
            self._logger.debug(
                "[NORMAL MOVEMENT] optimal_x is None, используем fallback"
            )
            return self._fallback_movement(current_x, paddle_speed)

        # Проверяем зацикливание
        self._change_strategy_if_looping()

        # Применяем альтернативную стратегию при необходимости
        if self._detect_loop_pattern():
            optimal_x = self._apply_alternative_strategy(optimal_x)

        # Адаптивный tolerance
        ball_vel_y = (
            self.current_game_state.ball_velocity.y if self.current_game_state else 5.0
        )
        is_critical = True  # Всегда критично для normal movement
        precision_tolerance = self._get_adaptive_tolerance(
            ball_vel_y,
            abs(optimal_x - current_x),
            paddle_speed,
            is_critical,
        )

        # Обновляем плавность
        if self._detect_jitter():
            self.smoothness_system["smoothness_penalty"] = min(
                1.0, self.smoothness_system["smoothness_penalty"] + 0.1
            )
        else:
            self.smoothness_system["smoothness_penalty"] = max(
                0.0, self.smoothness_system["smoothness_penalty"] - 0.05
            )

        distance_to_optimal = abs(optimal_x - current_x)
        min_movement_distance = self.smoothness_system["min_movement_distance"]

        self._logger.debug(
            f"[NORMAL MOVEMENT] current_x={current_x:.1f}, optimal_x={optimal_x:.1f}, "
            f"distance={distance_to_optimal:.1f}px"
        )

        if distance_to_optimal < min_movement_distance:
            if distance_to_optimal <= precision_tolerance:
                return 0
            else:
                smooth_movement = self._calculate_smooth_movement(
                    current_x, optimal_x, distance_to_optimal
                )
                return smooth_movement
        elif distance_to_optimal <= precision_tolerance:
            return 0
        else:
            # Адаптивная скорость
            adjusted_paddle_speed = paddle_speed
            if self.current_game_state:
                base_speed_multiplier = (
                    15.0
                    if distance_to_optimal > 150
                    else (12.0 if distance_to_optimal > 100 else 10.0)
                )
                adjusted_paddle_speed = int(paddle_speed * base_speed_multiplier)
                adjusted_paddle_speed = max(
                    int(paddle_speed * 0.8), adjusted_paddle_speed
                )

            movement = self.position_optimizer.calculate_paddle_movement(
                current_x, optimal_x, adjusted_paddle_speed
            )

            if movement == 0 and optimal_x != current_x:
                movement = self._fallback_movement(current_x, paddle_speed)

            self._update_loop_tracking(movement, current_x, optimal_x)
            self._update_smoothness_tracking(movement, current_x)

            return movement


# Для обратной совместимости: импорты из подмодулей
__all__ = ["PaddleMovementStrategy"]
