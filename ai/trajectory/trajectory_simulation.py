"""
Модуль симуляции траектории для TrajectoryPredictor.
Содержит методы для расчета траектории мяча.
"""

import math
from typing import Dict, List, Optional

from ai.game_state import GameState, Point


class TrajectorySimulator:
    """Класс для симуляции траектории мяча"""

    def __init__(self, screen_width: int = 800, screen_height: int = 600):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.gravity = 0.5
        self.ball_radius = 8

    def simulate_trajectory(
        self, game_state: GameState, max_points: int = 120
    ) -> List[Point]:
        """Симулирует траекторию мяча"""
        trajectory = []
        sim_ball = Point(game_state.ball_position.x, game_state.ball_position.y)
        sim_vel = Point(game_state.ball_velocity.x, game_state.ball_velocity.y)

        sim_bricks = self._create_bricks_copy(game_state)

        for _ in range(max_points):
            trajectory.append(Point(sim_ball.x, sim_ball.y))

            next_x = sim_ball.x + sim_vel.x
            next_y = sim_ball.y + sim_vel.y

            # Отскок от стен
            if next_x <= 0 or next_x >= self.screen_width:
                sim_vel.x *= -1
                next_x = max(0, min(self.screen_width, next_x))

            if next_y <= 0:
                sim_vel.y *= -1
                next_y = max(0, next_y)

            # Столкновение с блоками
            if sim_bricks:
                next_x, next_y, sim_vel = self._handle_brick_collision(
                    sim_bricks, next_x, next_y, sim_vel
                )

            sim_ball = Point(next_x, next_y)

            if next_y >= self.screen_height:
                break

        return trajectory

    def simulate_intersection(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """Симулирует движение до платформы"""
        ball_x = game_state.ball_position.x
        ball_y = game_state.ball_position.y
        vel_x = game_state.ball_velocity.x
        vel_y = game_state.ball_velocity.y

        if abs(vel_y) < 0.1 or vel_y <= 0:
            return None

        time_to_paddle = (paddle_y - ball_y) / vel_y
        if time_to_paddle <= 0 or time_to_paddle > 1000:
            return None

        ball_radius = self.ball_radius
        min_x = ball_radius
        max_x = self.screen_width - ball_radius

        current_x = ball_x
        current_vel_x = vel_x
        remaining_time = time_to_paddle

        while remaining_time > 0 and abs(current_vel_x) > 0.001:
            new_x = current_x + current_vel_x * remaining_time

            if new_x < min_x:
                time_to_wall = (
                    (min_x - current_x) / current_vel_x if current_vel_x < 0 else 0
                )
                if time_to_wall > 0 and time_to_wall < remaining_time:
                    current_x = min_x
                    remaining_time -= time_to_wall
                    current_vel_x = -current_vel_x
                else:
                    current_x = new_x
                    break
            elif new_x > max_x:
                time_to_wall = (
                    (max_x - current_x) / current_vel_x if current_vel_x > 0 else 0
                )
                if time_to_wall > 0 and time_to_wall < remaining_time:
                    current_x = max_x
                    remaining_time -= time_to_wall
                    current_vel_x = -current_vel_x
                else:
                    current_x = new_x
                    break
            else:
                current_x = new_x
                break

        return Point(int(current_x), int(paddle_y))

    def simulate_full_trajectory(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """Полная симуляция с учетом блоков и стен"""
        ball_x = game_state.ball_position.x
        ball_y = game_state.ball_position.y
        vel_x = game_state.ball_velocity.x
        vel_y = game_state.ball_velocity.y

        if abs(vel_y) < 0.1:
            return None

        time_to_paddle = (paddle_y - ball_y) / vel_y
        if time_to_paddle <= 0 or time_to_paddle > 1000:
            return None

        ball_speed = math.sqrt(vel_x**2 + vel_y**2)
        max_iterations = 100 if ball_speed >= 50 else (150 if ball_speed >= 40 else 300)

        sim_x = float(ball_x)
        sim_y = float(ball_y)
        sim_vel_x = float(vel_x)
        sim_vel_y = float(vel_y)
        remaining_time = float(time_to_paddle)

        sim_bricks = self._create_bricks_copy(game_state)

        for _ in range(max_iterations):
            if remaining_time <= 0:
                break

            time_to_wall = self._calculate_time_to_wall(sim_x, sim_vel_x)
            time_to_brick, hit_brick = self._calculate_time_to_brick(
                sim_x, sim_y, sim_vel_x, sim_vel_y, sim_bricks
            )

            next_event_time = min(time_to_wall, time_to_brick, remaining_time)

            if next_event_time <= 0:
                sim_x += sim_vel_x * remaining_time
                remaining_time = 0
                break
            elif (
                time_to_brick > 0
                and time_to_brick <= time_to_wall
                and time_to_brick <= remaining_time
            ):
                sim_x += sim_vel_x * time_to_brick
                sim_y += sim_vel_y * time_to_brick
                remaining_time -= time_to_brick
                sim_vel_y = -abs(sim_vel_y)

                if hit_brick and hit_brick in sim_bricks:
                    sim_bricks.remove(hit_brick)
            elif time_to_wall > 0 and time_to_wall <= remaining_time:
                sim_x += sim_vel_x * time_to_wall
                sim_y += sim_vel_y * time_to_wall
                remaining_time -= time_to_wall
                sim_vel_x = -sim_vel_x
                from ai.config import PaddleConfig

                boundary_offset = (
                    self.config.paddle.boundary_offset
                    if hasattr(self, "config")
                    else PaddleConfig.boundary_offset
                )
                sim_x = max(
                    boundary_offset, min(self.screen_width - boundary_offset, sim_x)
                )
            else:
                sim_x += sim_vel_x * remaining_time
                remaining_time = 0
                break

        self.ball_radius
        from ai.config import PaddleConfig

        boundary_offset = (
            self.config.paddle.boundary_offset
            if hasattr(self, "config")
            else PaddleConfig.boundary_offset
        )
        sim_x = max(boundary_offset, min(self.screen_width - boundary_offset, sim_x))
        return Point(int(sim_x), int(paddle_y))

    def _create_bricks_copy(self, game_state: GameState) -> List[Dict]:
        """Создает копию списка блоков для симуляции"""
        sim_bricks = []
        if game_state.remaining_bricks:
            for brick in game_state.remaining_bricks:
                brick_data = {
                    "left": getattr(brick, "left", getattr(brick, "x", 0)),
                    "right": getattr(
                        brick,
                        "right",
                        getattr(brick, "left", getattr(brick, "x", 0))
                        + getattr(brick, "width", 60),
                    ),
                    "top": getattr(brick, "top", getattr(brick, "y", 0)),
                    "bottom": getattr(
                        brick,
                        "bottom",
                        getattr(brick, "top", getattr(brick, "y", 0))
                        + getattr(brick, "height", 20),
                    ),
                }
                sim_bricks.append(brick_data)
        return sim_bricks

    def _handle_brick_collision(
        self, sim_bricks: List[Dict], next_x: float, next_y: float, sim_vel: Point
    ) -> tuple:
        """Обрабатывает столкновение с блоками"""
        ball_radius = self.ball_radius
        for brick_data in sim_bricks[:]:
            brick_left = brick_data["left"]
            brick_right = brick_data["right"]
            brick_top = brick_data["top"]
            brick_bottom = brick_data["bottom"]

            if (
                brick_left - ball_radius <= next_x <= brick_right + ball_radius
                and brick_top - ball_radius <= next_y <= brick_bottom + ball_radius
            ):
                center_in_brick = (
                    brick_left <= next_x <= brick_right
                    and brick_top <= next_y <= brick_bottom
                )

                closest_x = max(brick_left, min(next_x, brick_right))
                closest_y = max(brick_top, min(next_y, brick_bottom))
                distance = math.sqrt(
                    (next_x - closest_x) ** 2 + (next_y - closest_y) ** 2
                )

                if center_in_brick or distance <= ball_radius:
                    sim_vel.y *= -1
                    sim_bricks.remove(brick_data)
                    break

        return next_x, next_y, sim_vel

    def _calculate_time_to_wall(self, sim_x: float, sim_vel_x: float) -> float:
        """Рассчитывает время до столкновения со стеной"""
        ball_radius = self.ball_radius
        if sim_vel_x > 0:
            return (
                (self.screen_width - ball_radius - sim_x) / sim_vel_x
                if sim_vel_x > 0
                else float("inf")
            )
        elif sim_vel_x < 0:
            return (
                (sim_x - ball_radius) / abs(sim_vel_x)
                if sim_vel_x < 0
                else float("inf")
            )
        return float("inf")

    def _calculate_time_to_brick(
        self,
        sim_x: float,
        sim_y: float,
        sim_vel_x: float,
        sim_vel_y: float,
        sim_bricks: List[Dict],
    ) -> tuple:
        """Рассчитывает время до столкновения с блоком"""
        time_to_brick = float("inf")
        hit_brick = None
        ball_radius = self.ball_radius

        if sim_bricks and sim_vel_y > 0:
            for brick_data in sim_bricks:
                brick_left = brick_data["left"]
                brick_right = brick_data["right"]
                brick_top = brick_data["top"]

                if (
                    brick_top >= sim_y
                    and brick_left - ball_radius <= sim_x <= brick_right + ball_radius
                ):
                    distance_to_brick_y = brick_top - ball_radius - sim_y
                    if distance_to_brick_y > 0 and sim_vel_y > 0:
                        time_this_brick = distance_to_brick_y / sim_vel_y
                        if time_this_brick < time_to_brick:
                            time_to_brick = time_this_brick
                            hit_brick = brick_data

        return time_to_brick, hit_brick


ball_radius = 8  # For use in _calculate_time_to_wall
