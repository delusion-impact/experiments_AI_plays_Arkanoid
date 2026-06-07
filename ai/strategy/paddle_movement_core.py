"""
Core часть стратегии движения платформы.

Содержит "настоящую" реализацию `PaddleMovementStrategy`.
Фасад `paddle_movement.py` импортирует и реэкспортирует этот класс,
чтобы сохранить совместимость существующих импортов.
"""

from typing import Any, Dict, Optional

from ..config import AIConfig
from ..game_state import GameState

# Система обучения удалена
LearningSystem = Any
from ..positioning.position_optimizer import PositionOptimizer
from .target_tracker import TargetTracker
from .zone_handler import ZoneHandler


class PaddleMovementStrategyBase:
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
        self.trajectory_predictor = trajectory_predictor
        self._predict_exact_landing_position = (
            predict_exact_landing_position_func
        )
        self.current_game_state = current_game_state

        self._last_ball_position = None
        self._last_ball_velocity = None

        # Инициализация для миксина предотвращения зацикливания
        self.settings_manager = None

    def _get_adaptive_early_zone_start(
        self, ball_speed: float, separation_zone_start: int
    ) -> int:
        if ball_speed >= 25:
            return separation_zone_start - 200
        elif ball_speed >= 15:
            return separation_zone_start - 100
        else:
            return separation_zone_start - 50

    def _detect_brick_bounce(self) -> bool:
        if (
            not self.current_game_state
            or not self._last_ball_position
            or not self._last_ball_velocity
        ):
            return False

        ball_x = self.current_game_state.ball_position.x
        ball_y = self.current_game_state.ball_position.y
        ball_vel_y = self.current_game_state.ball_velocity.y

        last_ball_x = self._last_ball_position.x
        last_ball_y = self._last_ball_position.y
        last_vel_y = self._last_ball_velocity.y

        if ball_y < 30:
            return False

        if last_vel_y > 0.5 and ball_vel_y < -1:
            self._logger.debug(
                f"[BOUNCE DETECT] Условие 1: direction change "
                f"({last_vel_y:.1f} -> {ball_vel_y:.1f})"
            )
            return True

        vel_y_change = abs(ball_vel_y - last_vel_y)
        if vel_y_change > 6:
            self._logger.debug(
                f"[BOUNCE DETECT] Условие 2: vel_y change {vel_y_change:.1f} > 6"
            )
            return True

        x_change = abs(ball_x - last_ball_x)
        y_change = ball_y - last_ball_y
        if (
            x_change > 15
            and y_change < -3
            and last_vel_y > 0
            and ball_vel_y < 0
        ):
            self._logger.debug(
                f"[BOUNCE DETECT] Условие 3: x_change={x_change:.1f}, "
                f"y_change={y_change:.1f}, direction reverse"
            )
            return True

        if (
            x_change > 12
            and abs(y_change) > 8
            and last_vel_y > 1
            and ball_vel_y < -1
        ):
            self._logger.debug(
                f"[BOUNCE DETECT] Условие 4: combined x_change={x_change:.1f}, "
                f"y_change={y_change:.1f}"
            )
            return True

        return False

    def _validate_state(self) -> bool:
        """
        Проверяет валидность состояния для движения платформы.

        Returns:
            True, если состояние валидно
        """
        if not self.current_game_state:
            return False

        ball_vel_y = (
            self.current_game_state.ball_velocity.y
            if hasattr(self.current_game_state, "ball_velocity")
            else 0
        )

        if ball_vel_y == 0:
            self._log_paddle_movement(
                self.current_game_state.paddle_position.x,
                self.current_game_state.paddle_position.x,
                "ball_vel_y_zero_warning",
                0.5,
            )

        return True

    # Остальная реализация остаётся в исходном модуле до следующего шага переноса.
