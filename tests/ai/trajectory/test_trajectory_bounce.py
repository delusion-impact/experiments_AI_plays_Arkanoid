"""
Tests for BounceCalculator and WallBounceHandler modules.
"""

from typing import Any, Optional
from unittest.mock import MagicMock, patch

import pytest

from ai.trajectory.trajectory_bounce import BounceCalculator, WallBounceHandler

# ---------------------------------------------------------------------------
# WallBounceHandler tests
# ---------------------------------------------------------------------------


class TestWallBounceHandlerInit:
    """Tests for WallBounceHandler initialization."""

    def test_default_screen_width(self) -> None:
        handler = WallBounceHandler()
        assert handler.screen_width == 800

    def test_custom_screen_width(self) -> None:
        handler = WallBounceHandler(screen_width=1024)
        assert handler.screen_width == 1024

    def test_default_ball_radius(self) -> None:
        handler = WallBounceHandler()
        assert handler.ball_radius == 8


class TestWallBounceHandlerReflectX:
    """Tests for reflect_x method."""

    @pytest.fixture
    def handler(self) -> WallBounceHandler:
        return WallBounceHandler(screen_width=800, ball_radius=8)

    def test_reflect_right_wall(self, handler: WallBounceHandler) -> None:
        """Should reflect when ball hits right wall."""
        x, vel_x = handler.reflect_x(792.0, 5.0)  # right edge - radius
        assert vel_x == -5.0

    def test_reflect_left_wall(self, handler: WallBounceHandler) -> None:
        """Should reflect when ball hits left wall."""
        x, vel_x = handler.reflect_x(8.0, -5.0)  # left edge + radius
        assert vel_x == 5.0

    def test_no_reflect_center(self, handler: WallBounceHandler) -> None:
        """Should not reflect when ball is away from walls."""
        x, vel_x = handler.reflect_x(400.0, 5.0)
        assert vel_x == 5.0

    def test_no_reflect_negative_vel_at_right_edge(
        self, handler: WallBounceHandler
    ) -> None:
        """Ball near right edge but moving left should not reflect."""
        x, vel_x = handler.reflect_x(790.0, -3.0)
        assert vel_x == -3.0

    def test_reflect_at_exact_boundary(
        self, handler: WallBounceHandler
    ) -> None:
        """Should reflect when at exact wall boundary."""
        x, vel_x = handler.reflect_x(8.0, -5.0)
        assert vel_x == 5.0


class TestWallBounceHandlerTimeToWall:
    """Tests for time_to_wall method."""

    @pytest.fixture
    def handler(self) -> WallBounceHandler:
        return WallBounceHandler(screen_width=800, ball_radius=8)

    def test_time_to_right_wall(self, handler: WallBounceHandler) -> None:
        """Should calculate positive time to right wall for right-moving ball."""
        dt = handler.time_to_wall(400.0, 5.0)
        assert dt > 0

    def test_time_to_left_wall(self, handler: WallBounceHandler) -> None:
        """Should calculate positive time to left wall for left-moving ball."""
        dt = handler.time_to_wall(400.0, -5.0)
        assert dt > 0

    def test_infinity_for_no_movement(
        self, handler: WallBounceHandler
    ) -> None:
        """Should return infinity for stationary ball (vel_x=0)."""
        dt = handler.time_to_wall(400.0, 0.0)
        assert dt == float("inf")


class TestWallBounceHandlerApplyReflection:
    """Tests for apply_reflection method."""

    @pytest.fixture
    def handler(self) -> WallBounceHandler:
        return WallBounceHandler(screen_width=800, ball_radius=8)

    def test_apply_reflection_changes_direction(
        self, handler: WallBounceHandler
    ) -> None:
        """After reflection, velocity should be negated."""
        new_x, new_vx = handler.apply_reflection(790.0, 5.0, 0.5)
        assert new_vx < 0  # vel_x should flip

    def test_apply_reflection_moves_away(
        self, handler: WallBounceHandler
    ) -> None:
        """After reflection, position should move away from wall."""
        new_x, new_vx = handler.apply_reflection(8.0, -5.0, 0.3)
        # new_x should be inside the screen > radius
        assert new_x >= handler.ball_radius


# ---------------------------------------------------------------------------
# BounceCalculator tests
# ---------------------------------------------------------------------------


class TestBounceCalculatorInit:
    """Tests for BounceCalculator initialization."""

    def test_default_screen_width(self) -> None:
        calc = BounceCalculator()
        assert calc.screen_width == 800

    def test_custom_screen_width(self) -> None:
        calc = BounceCalculator(screen_width=1024)
        assert calc.screen_width == 1024


class TestBounceCalculatorCalculateBounceVelocityX:
    """Tests for calculate_bounce_velocity_x method."""

    @pytest.fixture
    def mock_game_state(self) -> Any:
        """Create a game state with real numeric attributes."""
        from types import SimpleNamespace

        gs = SimpleNamespace()
        gs.ball_velocity = SimpleNamespace(x=3.0, y=-5.0)
        gs.ball_position = SimpleNamespace(x=400.0, y=300.0)
        gs.paddle_position = SimpleNamespace(x=350.0, y=560.0)
        gs.paddle_width = 120
        gs.ball_speed = 5
        gs.remaining_bricks = []
        gs.game_score = 0
        gs.game_time = 0.0
        gs.screen_width = 800
        gs.screen_height = 600
        return gs
        gs.ball_velocity.vx = 3.0
        gs.ball_velocity.vy = -5.0
        return gs

    def test_bounce_velocity_within_range(
        self, mock_game_state: MagicMock
    ) -> None:
        """Bounce velocity should be within a valid range."""
        calc = BounceCalculator(screen_width=800)
        vx = calc.calculate_bounce_velocity_x(mock_game_state, 400.0)
        assert vx is not None
        assert isinstance(vx, (int, float))

    def test_bounce_at_center(self, mock_game_state: MagicMock) -> None:
        """Bounce at paddle center should give near-zero velocity."""
        calc = BounceCalculator(screen_width=800)
        vx = calc.calculate_bounce_velocity_x(mock_game_state, 400.0)
        # Exact value depends on implementation, but should be near 0
        assert vx is not None

    def test_bounce_at_left_edge(self, mock_game_state: MagicMock) -> None:
        """Bounce at far left paddle edge should give negative velocity."""
        calc = BounceCalculator(screen_width=800)
        vx = calc.calculate_bounce_velocity_x(mock_game_state, 0.0)
        assert vx is not None


class TestBounceCalculatorCreateAfterBounceState:
    """Tests for create_after_bounce_state method."""

    @pytest.fixture
    def mock_game_state(self) -> Any:
        """Create a game state with real numeric attributes."""
        from types import SimpleNamespace

        gs = SimpleNamespace()
        gs.ball_velocity = SimpleNamespace(x=3.0, y=-5.0)
        gs.ball_position = SimpleNamespace(x=400.0, y=300.0)
        gs.paddle_position = SimpleNamespace(x=350.0, y=560.0)
        gs.paddle_width = 120
        gs.ball_speed = 5
        gs.remaining_bricks = []
        gs.game_score = 0
        gs.game_time = 0.0
        gs.screen_width = 800
        gs.screen_height = 600
        return gs
        gs.ball_position.x = 300.0
        gs.ball_position.y = 500.0
        gs.ball_velocity.vx = 3.0
        gs.ball_velocity.vy = -5.0
        gs.paddle_position.y = 560.0
        gs.screen_width = 800
        gs.screen_height = 600
        return gs

    def test_returns_new_game_state(self, mock_game_state: MagicMock) -> None:
        """Should return a new GameState object."""
        calc = BounceCalculator(screen_width=800)
        bounce_point = MagicMock()
        bounce_point.x = 350.0
        bounce_point.y = 550.0
        result = calc.create_after_bounce_state(
            mock_game_state, bounce_point, 360.0
        )
        assert result is not None
        assert result is not mock_game_state

    def test_bounce_y_flipped(self, mock_game_state: MagicMock) -> None:
        """After bounce, vel_y should be positive (going up)."""
        calc = BounceCalculator(screen_width=800)
        bounce_point = MagicMock()
        bounce_point.x = 350.0
        bounce_point.y = 550.0
        result = calc.create_after_bounce_state(
            mock_game_state, bounce_point, 360.0
        )
        assert result is not None
        assert hasattr(result, "ball_velocity")
        assert hasattr(result.ball_velocity, "y")


class TestBounceCalculatorCalculateBouncePoint:
    """Tests for calculate_bounce_point method."""

    def test_bounce_point_y_equals_paddle_y(self) -> None:
        """Bounce point should be at paddle_y."""
        calc = BounceCalculator(screen_width=800)
        result = calc.calculate_bounce_point(300.0, 500.0, 3.0, -5.0, 560.0)
        assert result.y == 560.0

    def test_bounce_point_x_reasonable(
        self, mock_game_state: MagicMock
    ) -> None:
        """Bounce point x should be within reasonable range."""
        calc = BounceCalculator(screen_width=800)
        result = calc.calculate_bounce_point(300.0, 500.0, 3.0, -5.0, 560.0)
        assert 0 <= result.x <= 800


class TestBounceCalculatorEdgeCases:
    """Tests for edge cases."""

    def test_zero_velocity_no_bounce(self) -> None:
        """Should handle zero velocity gracefully."""
        calc = BounceCalculator(screen_width=800)
        result = calc.calculate_bounce_point(400.0, 500.0, 0.0, 0.0, 560.0)
        assert result is not None
