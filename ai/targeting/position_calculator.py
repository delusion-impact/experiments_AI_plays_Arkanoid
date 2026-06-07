"""
Модуль для расчета позиций платформы для прицеливания.

Содержит класс PositionCalculator (фасад) для расчета оптимальных позиций платформы.
Реализация логики вынесена в отдельные модули:
- safety_helpers.py: безопасное позиционирование
- offset_calculations.py: расчет смещений на платформе
- few_bricks_calculator.py: расчет для малого количества кирпичей

Все публичные методы и интерфейс сохранены полностью для обратной совместимости.
"""

from typing import Any, Optional

from ..config import AIConfig
from ..game_state import GameState
from ..trajectory.trajectory_prediction import TrajectoryPredictor
from .few_bricks_calculator import calculate_precise_position_for_few_bricks
from .offset_calculations import (
    adjust_offset_from_history,
    calculate_optimal_offset,
)
from .safety_helpers import ensure_safe_paddle_position

# Константы расчёта позиций
SAFE_SCREEN_MARGIN: int = 30
DEFAULT_BRICK_HEIGHT: int = 20


class PositionCalculator:
    """
    Класс для расчета позиций платформы для прицеливания.

    Этот класс является фасадом - вся бизнес-логика вынесена в отдельные модули.
    Интерфейс полностью обратно совместим с предыдущей реализацией.
    """

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        paddle_width: int,
        config: AIConfig,
        trajectory_predictor: TrajectoryPredictor,
        targeting_system: Any,
    ):
        """
        Инициализация PositionCalculator.

        Args:
            screen_width: Ширина экрана
            screen_height: Высота экрана
            paddle_width: Ширина платформы
            config: Конфигурация AI
            trajectory_predictor: Предиктор траектории
            targeting_system: Система прицеливания
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.paddle_width = paddle_width
        self.config = config
        self.trajectory_predictor = trajectory_predictor
        self.targeting_system = targeting_system

    def _ensure_safe_paddle_position(
        self,
        paddle_center_x: float,
        landing_x: float,
        paddle_half_width: float,
    ) -> float:
        """Ограничивает позицию платформы границами экрана."""
        safe_margin = 15
        min_position = paddle_half_width + safe_margin
        max_position = (
            self.screen_width
            - paddle_half_width
            - safe_margin
            - self.config.paddle.boundary_offset
        )
        return max(min_position, min(max_position, paddle_center_x))

    def calculate_optimal_offset(
        self, landing_x: float, target_brick: Any, game_state: GameState
    ) -> float:
        """Рассчитывает оптимальное смещение на платформе для попадания в кубик."""
        return calculate_optimal_offset(
            landing_x,
            target_brick,
            game_state,
            self.paddle_width,
            self.targeting_system.hit_patterns,
        )

    def adjust_offset_from_history(
        self, offset: float, target_brick: Any
    ) -> float:
        """Корректирует смещение на основе истории успешных ударов."""
        return adjust_offset_from_history(
            offset, target_brick, self.targeting_system.hit_patterns
        )

    def calculate_precise_position_for_few_bricks(
        self, landing_x: float, game_state: GameState
    ) -> Optional[float]:
        """Вычисляет точную позицию платформы для попадания в оставшиеся блоки."""
        return calculate_precise_position_for_few_bricks(
            landing_x,
            game_state,
            self.screen_width,
            self.paddle_width,
            self.config,
            self.trajectory_predictor,
        )

    def calculate_position_with_target_brick(
        self,
        landing_x: float,
        target_brick: Any,
        game_state: GameState,
        zones: dict,
    ) -> Optional[float]:
        """Рассчитывает позицию с учетом целевого кирпича."""
        # Валидация входных параметров
        if landing_x is None:
            return None
        if not target_brick:
            return None
        if not game_state:
            return None
        if zones is None:
            zones = {}

        # Защита от отсутствия атрибутов в self
        if (
            not hasattr(self, "targeting_system")
            or self.targeting_system is None
        ):
            return None
        if not hasattr(self, "paddle_width") or self.paddle_width <= 0:
            return None

        optimal_offset = self.calculate_optimal_offset(
            landing_x, target_brick, game_state
        )
        self.targeting_system.target_brick = target_brick
        self.targeting_system.optimal_offset = optimal_offset

        paddle_half_width = self.paddle_width / 2
        optimal_position = landing_x - (optimal_offset * paddle_half_width)

        boundary_offset = self.config.paddle.boundary_offset
        min_position = paddle_half_width + boundary_offset
        max_position = self.screen_width - paddle_half_width - boundary_offset
        optimal_position = max(
            min_position, min(max_position, optimal_position)
        )

        paddle_left_edge = optimal_position - paddle_half_width
        paddle_right_edge = optimal_position + paddle_half_width
        if paddle_left_edge < SAFE_SCREEN_MARGIN:
            optimal_position = SAFE_SCREEN_MARGIN + paddle_half_width
        elif paddle_right_edge > self.screen_width - SAFE_SCREEN_MARGIN:
            optimal_position = (
                self.screen_width - SAFE_SCREEN_MARGIN - paddle_half_width
            )

        optimal_position = self._ensure_safe_paddle_position(
            optimal_position, landing_x, paddle_half_width
        )

        return optimal_position

    def calculate_position_for_max_destruction(
        self, landing_x: float, game_state: GameState
    ) -> Optional[float]:
        """Вычисляет позицию платформы для максимизации разрушений."""
        # Валидация входных параметров
        if landing_x is None:
            return None
        if not game_state:
            return None

        # Защита от отсутствия атрибутов
        if (
            not hasattr(self, "trajectory_predictor")
            or self.trajectory_predictor is None
        ):
            return None
        if not hasattr(self, "paddle_width") or self.paddle_width <= 0:
            return None
        if not hasattr(game_state, "paddle_position"):
            return None

        paddle_y = game_state.paddle_position.y
        paddle_center = game_state.paddle_position.x
        paddle_half_width = self.paddle_width / 2

        test_offsets = [-1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0]
        best_offset = 0.0
        best_destruction_count = 0

        intersection_point = (
            self.trajectory_predictor.predict_paddle_intersection(
                game_state, paddle_y
            )
        )

        if intersection_point is None:
            return None

        for offset in test_offsets:
            paddle_cx = landing_x - (offset * paddle_half_width)

            min_paddle = paddle_half_width + self.config.paddle.boundary_offset
            max_paddle = (
                self.screen_width
                - paddle_half_width
                - self.config.paddle.boundary_offset
            )
            paddle_cx = max(min_paddle, min(max_paddle, paddle_cx))

            after_bounce_trajectory = (
                self.trajectory_predictor.predict_after_bounce_trajectory(
                    game_state,
                    intersection_point,
                    intersection_point.x,
                    paddle_center_x=paddle_cx,
                )
            )

            destruction_count = 0
            ball_radius = self.config.ball.radius
            hit_bricks = set()

            for point in after_bounce_trajectory:
                if not hasattr(point, "x") or not hasattr(point, "y"):
                    continue

                for brick in game_state.remaining_bricks:
                    brick_id = id(brick)
                    if brick_id in hit_bricks:
                        continue

                    brick_x = getattr(brick, "x", 0)
                    brick_y = getattr(brick, "y", 0)
                    brick_width = getattr(
                        brick, "width", self.config.brick.default_width
                    )
                    brick_height = getattr(
                        brick, "height", DEFAULT_BRICK_HEIGHT
                    )

                    if (
                        brick_x - ball_radius
                        <= point.x
                        <= brick_x + brick_width + ball_radius
                        and brick_y - ball_radius
                        <= point.y
                        <= brick_y + brick_height + ball_radius
                    ):
                        hit_bricks.add(brick_id)
                        destruction_count += 1

            if destruction_count > best_destruction_count:
                best_destruction_count = destruction_count
                best_offset = offset

        optimal_position = landing_x - (best_offset * paddle_half_width)

        min_position = paddle_half_width
        max_position = (
            self.screen_width
            - paddle_half_width
            - self.config.paddle.boundary_offset
        )
        optimal_position = max(
            min_position, min(max_position, optimal_position)
        )

        optimal_position = self._ensure_safe_paddle_position(
            optimal_position, landing_x, paddle_half_width
        )

        return optimal_position
