"""
Модуль расчета отскоков для TrajectoryPredictor.
Содержит методы для расчета скорости и позиции после отскока.
"""

import random

from ..game_state import GameState, Point


class BounceCalculator:
    """Класс для расчета отскоков мяча от платформы"""

    def __init__(self, screen_width: int = 800):
        self.screen_width = screen_width

    def calculate_bounce_velocity_x(
        self, game_state: GameState, bounce_x: float
    ) -> float:
        """
        Рассчитывает горизонтальную скорость после отскока
        на основе точки попадания на платформе
        """
        paddle_center = game_state.paddle_position.x
        relative_offset = (bounce_x - paddle_center) / (
            game_state.paddle_width / 2
        )

        relative_offset = max(-1.0, min(1.0, relative_offset))

        max_horizontal_speed = game_state.ball_speed - 1
        new_vel_x = int(relative_offset * max_horizontal_speed)

        if abs(relative_offset) < 0.2:
            new_vel_x += random.choice([-1, 1]) * random.randint(1, 2)

        new_vel_x = max(
            -max_horizontal_speed, min(max_horizontal_speed, new_vel_x)
        )

        return new_vel_x

    def create_after_bounce_state(
        self, game_state: GameState, bounce_point: Point, bounce_x: float
    ) -> GameState:
        """Создает состояние игры для симуляции после отскока"""
        new_vel_x = self.calculate_bounce_velocity_x(game_state, bounce_x)
        new_vel_y = -abs(game_state.ball_velocity.y)

        return GameState(
            ball_position=bounce_point,
            ball_velocity=Point(new_vel_x, new_vel_y),
            paddle_position=game_state.paddle_position,
            paddle_width=game_state.paddle_width,
            remaining_bricks=game_state.remaining_bricks,
            game_score=game_state.game_score,
            game_time=game_state.game_time,
            ball_speed=game_state.ball_speed,
        )

    def calculate_bounce_point(
        self,
        ball_x: float,
        ball_y: float,
        vel_x: float,
        vel_y: float,
        paddle_y: float,
    ) -> Point:
        """Рассчитывает точку отскока на платформе"""
        if vel_y <= 0:
            return Point(int(ball_x), int(paddle_y))

        time_to_paddle = (paddle_y - ball_y) / vel_y
        if time_to_paddle <= 0:
            return Point(int(ball_x), int(paddle_y))

        final_x = ball_x + vel_x * time_to_paddle

        ball_radius = 8
        min_x = ball_radius
        max_x = self.screen_width - ball_radius

        if final_x < min_x:
            distance_to_wall = ball_x - min_x
            time_to_wall = distance_to_wall / abs(vel_x) if vel_x < 0 else 0
            if time_to_wall > 0 and time_to_wall < time_to_paddle:
                remaining_time = time_to_paddle - time_to_wall
                final_x = min_x + abs(vel_x) * remaining_time
                if final_x > max_x:
                    excess = final_x - max_x
                    final_x = max_x - excess
        elif final_x > max_x:
            distance_to_wall = max_x - ball_x
            time_to_wall = distance_to_wall / vel_x if vel_x > 0 else 0
            if time_to_wall > 0 and time_to_wall < time_to_paddle:
                remaining_time = time_to_paddle - time_to_wall
                final_x = max_x - abs(vel_x) * remaining_time
                if final_x < min_x:
                    excess = min_x - final_x
                    final_x = min_x + excess

        from ..config import PaddleConfig

        boundary_offset = (
            self.config.paddle.boundary_offset
            if hasattr(self, "config")
            else PaddleConfig.boundary_offset
        )
        final_x = max(boundary_offset, min(max_x - boundary_offset, final_x))
        return Point(int(final_x), int(paddle_y))


class WallBounceHandler:
    """Обработчик отскоков от стен"""

    def __init__(self, screen_width: int = 800, ball_radius: int = 8):
        self.screen_width = screen_width
        self.ball_radius = ball_radius

    def reflect_x(self, x: float, vel_x: float) -> tuple:
        """Обрабатывает отскок от боковых стен"""
        if x <= self.ball_radius:
            return self.ball_radius, -vel_x
        elif x >= self.screen_width - self.ball_radius:
            return self.screen_width - self.ball_radius, -vel_x
        return x, vel_x

    def time_to_wall(self, x: float, vel_x: float) -> float:
        """Рассчитывает время до столкновения со стеной"""
        if abs(vel_x) < 0.001:
            return float("inf")

        if vel_x > 0:
            return (self.screen_width - self.ball_radius - x) / vel_x
        elif vel_x < 0:
            return (x - self.ball_radius) / abs(vel_x)
        return float("inf")

    def apply_reflection(self, x: float, vel_x: float, time: float) -> tuple:
        """Применяет отражение и возвращает новую позицию и скорость"""
        new_x = x + vel_x * time
        new_vel_x = vel_x

        if new_x <= self.ball_radius:
            new_x = self.ball_radius
            new_vel_x = -vel_x
        elif new_x >= self.screen_width - self.ball_radius:
            new_x = self.screen_width - self.ball_radius
            new_vel_x = -vel_x

        return new_x, new_vel_x
