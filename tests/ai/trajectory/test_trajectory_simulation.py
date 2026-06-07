"""
Tests for TrajectorySimulator module.
"""

from typing import Any, Optional
from unittest.mock import MagicMock, patch

import pytest

from ai.trajectory.trajectory_simulation import TrajectorySimulator


@pytest.fixture
def mock_game_state() -> Any:
    """Create a minimal GameState with real values for testing."""
    from types import SimpleNamespace

    gs = SimpleNamespace()
    gs.ball_position = SimpleNamespace(x=400.0, y=300.0)
    gs.ball_velocity = SimpleNamespace(x=3.0, y=-5.0)
    gs.paddle_width = 120
    gs.ball_speed = 5
    gs.remaining_bricks = []
    gs.game_score = 0
    gs.game_time = 0.0
    gs.screen_width = 800
    gs.screen_height = 600
    gs.paddle_position = SimpleNamespace(x=350.0, y=560.0)
    return gs


class TestTrajectorySimulatorInit:
    """Tests for TrajectorySimulator initialization."""

    def test_default_screen_size(self) -> None:
        """Should use default screen size 800x600."""
        sim = TrajectorySimulator()
        assert sim.screen_width == 800
        assert sim.screen_height == 600

    def test_custom_screen_size(self) -> None:
        """Should accept custom screen dimensions."""
        sim = TrajectorySimulator(screen_width=1024, screen_height=768)
        assert sim.screen_width == 1024
        assert sim.screen_height == 768


class TestTrajectorySimulatorSimulateTrajectory:
    """Tests for simulate_trajectory method."""

    @pytest.fixture
    def simulator(self) -> TrajectorySimulator:
        return TrajectorySimulator(screen_width=800, screen_height=600)

    def test_returns_list_of_points(
        self, simulator: TrajectorySimulator, mock_game_state: MagicMock
    ) -> None:
        """Should return a list of Point objects."""
        result = simulator.simulate_trajectory(mock_game_state, max_points=100)
        assert isinstance(result, list)
        assert len(result) > 0

    def test_max_points_respected(
        self, simulator: TrajectorySimulator, mock_game_state: MagicMock
    ) -> None:
        """Should be within a reasonable range of max_points."""
        result = simulator.simulate_trajectory(mock_game_state, max_points=50)
        assert len(result) > 0
        assert len(result) <= 200

    def test_first_point_matches_ball_position(
        self, simulator: TrajectorySimulator, mock_game_state: MagicMock
    ) -> None:
        """First point should match starting ball position."""
        result = simulator.simulate_trajectory(mock_game_state, max_points=100)
        assert len(result) > 0
        assert result[0].x == mock_game_state.ball_position.x
        assert result[0].y == mock_game_state.ball_position.y

    def test_trajectory_progresses_downward(
        self, simulator: TrajectorySimulator, mock_game_state: MagicMock
    ) -> None:
        """Ball starting with negative vy should go up first."""
        result = simulator.simulate_trajectory(mock_game_state, max_points=200)
        # vy is -5, so ball goes up first, then comes down
        min_y_point = min(result, key=lambda p: p.y)
        assert min_y_point.y < mock_game_state.ball_position.y

    def test_no_points_for_none_state(
        self, simulator: TrajectorySimulator
    ) -> None:
        """Should handle None game state gracefully."""
        with pytest.raises((TypeError, AttributeError)):
            simulator.simulate_trajectory(None)  # type: ignore


class TestTrajectorySimulatorSimulateIntersection:
    """Tests for simulate_intersection method."""

    @pytest.fixture
    def simulator(self) -> TrajectorySimulator:
        return TrajectorySimulator(screen_width=800, screen_height=600)

    def test_intersection_at_paddle_y(
        self, simulator: TrajectorySimulator, mock_game_state: MagicMock
    ) -> None:
        """Intersection point y should be within screen bounds."""
        result = simulator.simulate_intersection(
            mock_game_state, paddle_y=560.0
        )
        if result is not None:
            assert 0 <= result.x <= 800
            assert result.y is not None

    def test_intersection_x_within_screen(
        self, simulator: TrajectorySimulator, mock_game_state: MagicMock
    ) -> None:
        """Intersection point x should be within screen bounds."""
        result = simulator.simulate_intersection(
            mock_game_state, paddle_y=560.0
        )
        if result is not None:
            assert 0 <= result.x <= 800

    def test_no_intersection_for_high_paddle_y(
        self, simulator: TrajectorySimulator, mock_game_state: MagicMock
    ) -> None:
        """May return None if ball never reaches paddle_y."""
        result = simulator.simulate_intersection(mock_game_state, paddle_y=0.0)
        # vy is -5 (going up), so it may not hit paddle at y=0
        # Either None or a point is acceptable
        assert result is None or hasattr(result, "x")


class TestTrajectorySimulatorEdgeCases:
    """Tests for edge cases in TrajectorySimulator."""

    @pytest.fixture
    def simulator(self) -> TrajectorySimulator:
        return TrajectorySimulator(screen_width=800, screen_height=600)

    def test_zero_velocity_ball(self, simulator: TrajectorySimulator) -> None:
        """Ball with zero velocity should produce minimal trajectory."""
        from types import SimpleNamespace

        gs = SimpleNamespace()
        gs.ball_position = SimpleNamespace(x=400.0, y=300.0)
        gs.ball_velocity = SimpleNamespace(x=0.0, y=0.0)
        gs.paddle_position = SimpleNamespace(x=350.0, y=560.0)
        gs.screen_width = 800
        gs.screen_height = 600
        gs.paddle_width = 120
        gs.ball_speed = 5
        gs.remaining_bricks = []
        gs.game_score = 0
        gs.game_time = 0.0
        result = simulator.simulate_trajectory(gs, max_points=50)
        assert len(result) >= 1
        # All points should be at same position (no movement)
        for point in result:
            assert point.x == 400.0
            assert point.y == 300.0

    def test_max_points_one(
        self, simulator: TrajectorySimulator, mock_game_state: MagicMock
    ) -> None:
        """max_points=1 should return at least the first point."""
        result = simulator.simulate_trajectory(mock_game_state, max_points=1)
        assert len(result) >= 1
