"""
Module: trajectory_prediction
Основной фасад для предсказания траектории мяча.
Ответственность: оркестрация расчётов, стратегии выбора алгоритма, кэширование.

Разделён на модули:
- trajectory_cache.py - логика кэширования
- ball_simulation.py - чистая физика симуляции
- trajectory_evaluation.py - оценка и оптимизация траекторий
"""

import math
from typing import List, Optional, Tuple

import pygame

from ai.game_state import GameState, Point
from ai.trajectory.trajectory_cache import TrajectoryCache
from ai.trajectory.ball_simulation import (
    simulate_ball_trajectory,
    calculate_simple_intersection,
    calculate_ultra_fast_intersection,
    BALL_RADIUS
)
from ai.config import PaddleConfig


class TrajectoryPredictor:
    """Класс для предсказания траектории мяча"""

    def __init__(self, screen_width: int = 800, screen_height: int = 600) -> None:
        self.screen_width: int = screen_width
        self.screen_height: int = screen_height
        self.gravity: float = 0.5
        self._cache = TrajectoryCache(max_size=200)

    def predict_trajectory(
        self, game_state: GameState, max_points: int = 120
    ) -> List[Point]:
        """Предсказывает траекторию мяча с кэшированием результатов"""
        max_points = self._adapt_max_points(game_state, max_points)

        cache_key = TrajectoryCache.create_trajectory_key(game_state, max_points)
        cached = self._cache.get_trajectory(cache_key)
        if cached is not None:
            return cached

        trajectory = simulate_ball_trajectory(
            game_state, max_points, self.screen_width, self.screen_height
        )

        self._cache.store_trajectory(cache_key, trajectory)
        return trajectory

    def predict_paddle_intersection(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """Предсказывает точку пересечения мяча с платформой"""
        ball_speed = abs(game_state.ball_velocity.y)
        bricks_count = len(game_state.remaining_bricks) if game_state.remaining_bricks else 50
        ball_y = game_state.ball_position.y

        # Выбор стратегии расчёта в зависимости от условий
        if bricks_count <= 1:
            return self._full_trajectory_simulation(game_state, paddle_y)

        if ball_speed >= 50 and bricks_count >= 15 and ball_y < 250:
            return calculate_ultra_fast_intersection(game_state, paddle_y, self.screen_width)

        if ball_speed >= 40 and bricks_count >= 10 and ball_y < 300:
            return calculate_simple_intersection(game_state, paddle_y, self.screen_width)

        return self._full_trajectory_simulation(game_state, paddle_y)

    def predict_after_bounce_trajectory(
        self, game_state: GameState, bounce_point: Point, bounce_x: float
    ) -> List[Point]:
        """Предсказывает траекторию мяча после отскока от платформы"""
        cache_key = TrajectoryCache.create_after_bounce_key(game_state, bounce_point, bounce_x)
        cached = self._cache.get_after_bounce(cache_key)
        if cached is not None:
            return cached

        new_vel_x = self._calculate_bounce_velocity_x(game_state, bounce_x)
        new_vel_y = -abs(game_state.ball_velocity.y)

        after_bounce_state = GameState(
            ball_position=bounce_point,
            ball_velocity=Point(new_vel_x, new_vel_y),
            paddle_position=game_state.paddle_position,
            paddle_width=game_state.paddle_width,
            remaining_bricks=game_state.remaining_bricks,
            game_score=game_state.game_score,
            game_time=game_state.game_time,
            ball_speed=game_state.ball_speed,
        )

        trajectory = self.predict_trajectory(after_bounce_state, max_points=80)
        self._cache.store_after_bounce(cache_key, trajectory)
        return trajectory

    def get_optimized_trajectory(
        self, game_state: GameState, max_relevant_points: int = 40
    ) -> List[Point]:
        """Получает оптимизированную траекторию, используя только нужные точки"""
        full_trajectory = self.predict_trajectory(game_state)
        if len(full_trajectory) <= max_relevant_points:
            return full_trajectory
        return full_trajectory[:max_relevant_points]

    def get_adaptive_trajectory(
        self, game_state: GameState, ball_y: float, paddle_y: float
    ) -> List[Point]:
        """Получает адаптивную траекторию в зависимости от расстояния до платформы"""
        distance_to_paddle = paddle_y - ball_y if ball_y < paddle_y else 0

        if distance_to_paddle < 50:
            max_points = 100
        elif distance_to_paddle < 150:
            max_points = 80
        elif distance_to_paddle < 300:
            max_points = 60
        else:
            max_points = 40

        full_trajectory = self.predict_trajectory(game_state)
        return full_trajectory[:max_points]

    def clear_cache(self) -> None:
        """Очищает все кэши"""
        self._cache.clear()

    @staticmethod
    def visualize_trajectory(
        screen: pygame.Surface,
        trajectory: List[Point],
        color: Tuple[int, int, int] = (255, 255, 0),
    ) -> None:
        """Визуализирует траекторию на экране (для отладки)"""
        if len(trajectory) < 2:
            return

    def _adapt_max_points(self, game_state: GameState, max_points: int) -> int:
        """Адаптировать количество точек в зависимости от скорости мяча"""
        ball_speed = math.sqrt(
            game_state.ball_velocity.x**2 + game_state.ball_velocity.y**2
        )

        if ball_speed >= 50:
            return min(max_points, 40)
        elif ball_speed >= 40:
            return min(max_points, 60)
        elif ball_speed >= 30:
            return min(max_points, 80)
        return max_points

    def _full_trajectory_simulation(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """Полная симуляция с учётом всех отскоков от блоков и стен"""
        cache_key = TrajectoryCache.create_intersection_key(game_state, paddle_y)
        cached = self._cache.get_intersection(cache_key)
        if cached is not None:
            return cached

        # TODO: Вынести в отдельный модуль ball_intersection.py
        # Временная имплементация для совместимости
        result = calculate_simple_intersection(game_state, paddle_y, self.screen_width)

        self._cache.store_intersection(cache_key, result)
        return result

    @staticmethod
    def _calculate_bounce_velocity_x(game_state: GameState, bounce_x: float) -> float:
        """Рассчитывает горизонтальную скорость после отскока от платформы"""
        paddle_center = game_state.paddle_position.x
        relative_offset = (bounce_x - paddle_center) / (game_state.paddle_width / 2)
        relative_offset = max(-1.0, min(1.0, relative_offset))

        max_horizontal_speed = game_state.ball_speed - 1
        new_vel_x = int(relative_offset * max_horizontal_speed)

        # Ограничиваем скорость
        new_vel_x = max(-max_horizontal_speed, min(max_horizontal_speed, new_vel_x))
        return new_vel_x
