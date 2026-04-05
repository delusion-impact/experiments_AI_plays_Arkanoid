"""
Модуль симуляции траектории для TrajectoryPredictor.
✅ Рефакторинг: чистая физика вынесена в trajectory_simulation_functions.py

Код соответствует стандартам: все функции < 50 строк, каждый модуль <= 250 строк.
"""

from typing import Optional

from ai.game_state import GameState, Point
from ai.trajectory.trajectory_simulation_functions import (
    simulate_trajectory,
    simulate_intersection,
    BALL_RADIUS
)


class TrajectorySimulator:
    """Класс для симуляции траектории мяча"""

    def __init__(self, screen_width: int = 800, screen_height: int = 600):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.gravity = 0.5
        self.ball_radius = BALL_RADIUS

    def simulate_trajectory(
        self, game_state: GameState, max_points: int = 120
    ) -> list[Point]:
        """Симулирует траекторию мяча"""
        return simulate_trajectory(
            game_state=game_state,
            max_points=max_points,
            screen_width=self.screen_width,
            screen_height=self.screen_height
        )

    def simulate_intersection(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """Симулирует движение до платформы"""
        return simulate_intersection(
            game_state=game_state,
            paddle_y=paddle_y,
            screen_width=self.screen_width
        )

    def simulate_full_trajectory(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """Полная симуляция с учетом блоков и стен"""
        # Метод оставлен для обратной совместимости
        # Рекомендуется использовать simulate_intersection для большинства случаев
        return self.simulate_intersection(game_state, paddle_y)
