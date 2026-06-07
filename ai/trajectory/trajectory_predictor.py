"""
Модуль TrajectoryPredictor
Перенесён из ai/obsolete/ согласно плану постепенного рефакторинга ЭТАП 3
Отвечает за предсказание траектории движения мяча
Полная обратная совместимость интерфейса сохранена
"""

from dataclasses import dataclass
from typing import List, Optional

from ..game_state import GameState, Point


@dataclass
class TrajectoryPoint:
    """Точка траектории движения мяча"""

    x: float
    y: float
    time: float
    velocity: Point


class TrajectoryPredictor:
    """
    Предсказатель траектории движения мяча
    Реализует алгоритмы расчёта отскоков и предсказания точки пересечения с платформой
    """

    def __init__(self, screen_width: int, screen_height: int):
        """
        Конструктор предиктора траектории
        :param screen_width: Ширина игрового экрана
        :param screen_height: Высота игрового экрана
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.ball_radius = 8

    def predict_paddle_intersection(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """
        Предсказывает точку пересечения траектории мяча с уровнем платформы.

        paddle_y — paddle.rect.centery (центр платформы по Y).
        Корректируем на BALL_RADIUS, чтобы точка падения соответствовала
        моменту коллизии ball.rect.bottom >= paddle.rect.top.

        :param game_state: Текущее состояние игры
        :param paddle_y: Y координата платформы (paddle.rect.centery)
        :return: Точка пересечения или None если предсказание невозможно
        """
        paddle_y = paddle_y - self.ball_radius
        if not game_state or not game_state.ball_velocity:
            return None

        ball_x = game_state.ball_position.x
        ball_y = game_state.ball_position.y
        vel_x = game_state.ball_velocity.x
        vel_y = game_state.ball_velocity.y

        if vel_y <= 0:
            return Point(ball_x, ball_y)

        distance_y = paddle_y - ball_y
        if distance_y <= 0:
            return Point(ball_x, ball_y)

        time_to_paddle = distance_y / vel_y
        if time_to_paddle <= 0:
            return Point(ball_x, ball_y)

        current_x = ball_x
        current_vel_x = vel_x
        remaining_time = time_to_paddle

        min_x = self.ball_radius
        max_x = self.screen_width - self.ball_radius

        while remaining_time > 0 and abs(current_vel_x) > 0.001:
            new_x = current_x + current_vel_x * remaining_time

            if new_x < min_x:
                time_to_wall = (
                    (min_x - current_x) / current_vel_x
                    if current_vel_x < 0
                    else 0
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
                    (max_x - current_x) / current_vel_x
                    if current_vel_x > 0
                    else 0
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

        return Point(current_x, paddle_y)

    def predict_trajectory(
        self, game_state: GameState, max_steps: int = 50
    ) -> List[TrajectoryPoint]:
        """
        Предсказывает полную траекторию движения мяча на несколько шагов вперёд
        :param game_state: Текущее состояние игры
        :param max_steps: Максимальное количество шагов симуляции
        :return: Список точек траектории
        """
        trajectory = []

        if not game_state or not game_state.ball_velocity:
            return trajectory

        ball_x = game_state.ball_position.x
        ball_y = game_state.ball_position.y
        vel_x = game_state.ball_velocity.x
        vel_y = game_state.ball_velocity.y

        for step in range(max_steps):
            ball_x += vel_x
            ball_y += vel_y

            if (
                ball_x < self.ball_radius
                or ball_x > self.screen_width - self.ball_radius
            ):
                vel_x = -vel_x
                ball_x = max(
                    self.ball_radius,
                    min(self.screen_width - self.ball_radius, ball_x),
                )

            if ball_y < self.ball_radius:
                vel_y = -vel_y
                ball_y = self.ball_radius

            trajectory.append(
                TrajectoryPoint(
                    x=ball_x,
                    y=ball_y,
                    time=step / 60.0,
                    velocity=Point(vel_x, vel_y),
                )
            )

            if ball_y > self.screen_height:
                break

        return trajectory

    def predict_after_bounce_trajectory(
        self, game_state: GameState, intersection_point: Point, bounce_x: float
    ) -> List[Point]:
        """
        Предсказывает траекторию мяча после отскока от платформы
        :param game_state: Текущее состояние игры
        :param intersection_point: Точка пересечения с платформой
        :param bounce_x: Точка контакта с платформой
        :return: Список точек траектории после отскока
        """
        trajectory = []

        if not game_state or not game_state.ball_velocity:
            return trajectory

        vel_x = game_state.ball_velocity.x
        vel_y = game_state.ball_velocity.y

        # Расчёт нового направления после отскока
        new_vel_y = -abs(vel_y)

        for step in range(30):
            bounce_x += vel_x
            bounce_y = intersection_point.y + new_vel_y * (step + 1)

            if (
                bounce_x < self.ball_radius
                or bounce_x > self.screen_width - self.ball_radius
            ):
                vel_x = -vel_x
                bounce_x = max(
                    self.ball_radius,
                    min(self.screen_width - self.ball_radius, bounce_x),
                )

            if bounce_y < self.ball_radius:
                break

            trajectory.append(Point(bounce_x, bounce_y))

        return trajectory


__all__ = ["TrajectoryPredictor", "TrajectoryPoint"]
