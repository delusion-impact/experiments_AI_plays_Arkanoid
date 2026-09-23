"""
Тесты для модуля ai/trajectory/ball_simulation.py
"""

import pygame

from ai.game_state import GameState, Point
from ai.trajectory.ball_simulation import (
    _handle_paddle_collision,
    _handle_wall_bounce_x,
    _handle_wall_bounce_y,
    simulate_ball_trajectory,
)


class TestBallSimulation:
    """Тесты для функции simulate_ball_trajectory."""

    def test_trajectory_with_paddle_reflection(self):
        """Тест: траектория отражается от платформы, а не проходит сквозь."""
        state = GameState(
            ball_position=Point(400, 500),
            ball_velocity=Point(0, 10),
            # paddle Rect(340, 540, 120, 15) → centerx=400, centery=547
            paddle_position=Point(400, 547),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=10,
        )
        trajectory = simulate_ball_trajectory(
            state, max_points=20, screen_width=800, screen_height=600
        )
        assert len(trajectory) > 0
        last_y = trajectory[-1].y
        # После отскока мяч должен лететь вверх (y уменьшается) или
        # последняя точка должна быть выше платформы (y < paddle_top)
        assert last_y < 540, f"Ball passed through paddle, last_y={last_y}"

    def test_trajectory_paddle_miss_left(self):
        """Тест: мяч летит мимо платформы слева — траектория уходит за экран."""
        state = GameState(
            ball_position=Point(10, 500),
            ball_velocity=Point(-5, 10),
            # paddle Rect(340, 540, 120, 15) → centerx=400, centery=547
            paddle_position=Point(400, 547),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=10,
        )
        trajectory = simulate_ball_trajectory(
            state, max_points=20, screen_width=800, screen_height=600
        )
        assert len(trajectory) > 0
        last_y = trajectory[-1].y
        # Мяч пролетает мимо и должен выйти за нижнюю границу
        assert last_y >= 600 or trajectory[-1].y >= 540

    def test_trajectory_bounces_off_brick(self):
        """Тест: мяч отскакивает от блока (векторная проверка столкновений)."""
        state = GameState(
            ball_position=Point(100, 50),
            ball_velocity=Point(0, 5),
            paddle_position=Point(700, 547),
            paddle_width=120,
            remaining_bricks=[pygame.Rect(80, 80, 60, 20)],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        trajectory = simulate_ball_trajectory(
            state, max_points=200, screen_width=800, screen_height=600
        )
        assert len(trajectory) > 0
        # Без отскока мяч ушёл бы вниз; после удара по блоку y < старта.
        assert min(point.y for point in trajectory) < 50

    def test_trajectory_paddle_edge_hit(self):
        """Тест: мяч попадает на край платформы и отражается."""
        state = GameState(
            ball_position=Point(350, 500),
            ball_velocity=Point(0, 10),
            # paddle Rect(340, 540, 120, 15) → centerx=400, centery=547
            paddle_position=Point(400, 547),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=10,
        )
        trajectory = simulate_ball_trajectory(
            state, max_points=30, screen_width=800, screen_height=600
        )
        assert len(trajectory) > 0
        last_y = trajectory[-1].y
        assert (
            last_y < 540
        ), f"Ball passed through paddle edge, last_y={last_y}"


class TestHandlePaddleCollision:
    """Тесты для _handle_paddle_collision.

    NOTE: paddle_x/paddle_y = paddle.rect.centerx/centery (как в game_state).
    Для paddle Rect(340, 540, 120, 15): centerx=400, centery=547.
    """

    def test_paddle_hit_center(self):
        """Тест: мяч попадает в центр платформы — отражается прямо."""
        result = _handle_paddle_collision(
            next_x=400,
            next_y=540,
            sim_vel=Point(0, 10),
            paddle_x=400,
            paddle_y=547,
            paddle_width=120,
            screen_width=800,
        )
        hit, _, new_y, new_vel = result
        assert hit is True
        assert new_vel.y < 0
        assert abs(new_vel.x) < abs(new_vel.y)

    def test_paddle_hit_left_side(self):
        """Тест: мяч попадает в левую часть платформы — отражается влево."""
        result = _handle_paddle_collision(
            next_x=360,
            next_y=540,
            sim_vel=Point(0, 10),
            paddle_x=400,
            paddle_y=547,
            paddle_width=120,
            screen_width=800,
        )
        hit, _, new_y, new_vel = result
        assert hit is True
        assert new_vel.y < 0
        assert new_vel.x < 0

    def test_paddle_hit_right_side(self):
        """Тест: мяч попадает в правую часть платформы — отражается вправо."""
        result = _handle_paddle_collision(
            next_x=450,
            next_y=540,
            sim_vel=Point(0, 10),
            paddle_x=400,
            paddle_y=547,
            paddle_width=120,
            screen_width=800,
        )
        hit, _, new_y, new_vel = result
        assert hit is True
        assert new_vel.y < 0
        assert new_vel.x > 0

    def test_ball_above_paddle_no_collision(self):
        """Тест: мяч выше платформы — столкновения нет."""
        result = _handle_paddle_collision(
            next_x=400,
            next_y=200,
            sim_vel=Point(0, -5),
            paddle_x=400,
            paddle_y=547,
            paddle_width=120,
            screen_width=800,
        )
        hit = result[0]
        assert hit is False

    def test_ball_moving_up_no_collision(self):
        """Тест: мяч движется вверх — столкновения нет."""
        result = _handle_paddle_collision(
            next_x=400,
            next_y=540,
            sim_vel=Point(0, -5),
            paddle_x=400,
            paddle_y=547,
            paddle_width=120,
            screen_width=800,
        )
        hit = result[0]
        assert hit is False

    def test_ball_miss_left_of_paddle(self):
        """Тест: мяч пролетает левее платформы — столкновения нет."""
        result = _handle_paddle_collision(
            next_x=200,
            next_y=540,
            sim_vel=Point(0, 10),
            paddle_x=400,
            paddle_y=547,
            paddle_width=120,
            screen_width=800,
        )
        hit = result[0]
        assert hit is False


class TestWallBounce:
    """Тесты для отскоков от стен."""

    def test_wall_bounce_x_left(self):
        new_x, new_vx = _handle_wall_bounce_x(-5, -10, 800)
        assert new_x == 8
        assert new_vx > 0

    def test_wall_bounce_x_right(self):
        new_x, new_vx = _handle_wall_bounce_x(805, 10, 800)
        assert new_x == 792
        assert new_vx < 0

    def test_wall_bounce_y_ceiling(self):
        new_y, new_vy = _handle_wall_bounce_y(-5, -10)
        assert new_y == 8
        assert new_vy > 0

    def test_no_bounce_in_bounds(self):
        """Тест: в пределах границ нет отскока."""
        new_x, new_vx = _handle_wall_bounce_x(400, 10, 800)
        assert new_x == 400
        assert new_vx == 10
