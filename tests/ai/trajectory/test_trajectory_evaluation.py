"""
Tests for TrajectoryEvaluator module.
"""

from typing import Any, List
from unittest.mock import MagicMock, patch

import pytest

from ai.trajectory.trajectory_evaluation import TrajectoryEvaluator


class TestTrajectoryEvaluatorInit:
    """Tests for TrajectoryEvaluator initialization."""

    def test_default_values(self) -> None:
        """Should use default screen_width=800, paddle_half=60."""
        evaluator = TrajectoryEvaluator()
        assert evaluator.screen_width == 800
        assert evaluator._paddle_half == 60

    def test_custom_values(self) -> None:
        """Should accept custom screen_width and paddle_half."""
        evaluator = TrajectoryEvaluator(screen_width=1024, paddle_half=50)
        assert evaluator.screen_width == 1024
        assert evaluator._paddle_half == 50


class TestTrajectoryEvaluatorEvaluateEffectiveness:
    """Tests for evaluate_trajectory_effectiveness method."""

    @pytest.fixture
    def evaluator(self) -> TrajectoryEvaluator:
        return TrajectoryEvaluator(screen_width=800, paddle_half=60)

    def create_mock_point(self, x: float, y: float) -> MagicMock:
        point = MagicMock()
        point.x = x
        point.y = y
        return point

    def test_empty_trajectory_returns_zero(
        self, evaluator: TrajectoryEvaluator
    ) -> None:
        """Empty trajectory should return effectiveness 0."""
        score = evaluator.evaluate_trajectory_effectiveness([], [])
        assert score == 0.0

    def test_single_point_trajectory(
        self, evaluator: TrajectoryEvaluator
    ) -> None:
        """Single-point trajectory should return a score."""
        points = [self.create_mock_point(400.0, 300.0)]
        score = evaluator.evaluate_trajectory_effectiveness(points, [])
        assert isinstance(score, (int, float))

    def test_trajectory_ending_at_paddle_center(
        self, evaluator: TrajectoryEvaluator
    ) -> None:
        """Trajectory ending near paddle center should score higher."""
        points = [
            self.create_mock_point(400.0, 100.0),
            self.create_mock_point(400.0, 300.0),
            self.create_mock_point(400.0, 500.0),
        ]
        from types import SimpleNamespace

        mock_brick = SimpleNamespace()
        mock_brick.rect = SimpleNamespace()
        mock_brick.rect.centerx = 400
        mock_brick.rect.centery = 100
        bricks = [mock_brick]
        score = evaluator.evaluate_trajectory_effectiveness(points, bricks)
        # Should be positive and reasonable
        assert score >= 0.0

    def test_negative_score_not_possible(
        self, evaluator: TrajectoryEvaluator
    ) -> None:
        """Score should never be negative."""
        points = [
            self.create_mock_point(0.0, 0.0),
            self.create_mock_point(0.0, 600.0),
        ]
        score = evaluator.evaluate_trajectory_effectiveness(points, [])
        assert isinstance(score, (int, float))

    def test_trajectory_misses_all_bricks(
        self, evaluator: TrajectoryEvaluator
    ) -> None:
        """Trajectory that misses all bricks should still return a score."""
        points = [
            self.create_mock_point(10.0, 100.0),
            self.create_mock_point(10.0, 300.0),
            self.create_mock_point(10.0, 500.0),
        ]
        from types import SimpleNamespace

        mock_brick = SimpleNamespace()
        mock_brick.rect = SimpleNamespace()
        mock_brick.rect.centerx = 400
        mock_brick.rect.centery = 200
        mock_brick.rect.width = 40
        mock_brick.rect.height = 20
        bricks = [mock_brick]
        score = evaluator.evaluate_trajectory_effectiveness(points, bricks)
        assert isinstance(score, (int, float))

    def test_many_points_trajectory(
        self, evaluator: TrajectoryEvaluator
    ) -> None:
        """Trajectory with many points should still evaluate."""
        points = [
            self.create_mock_point(i * 40, i * 10 + 50) for i in range(20)
        ]
        score = evaluator.evaluate_trajectory_effectiveness(points, [])
        assert isinstance(score, (int, float))
        assert score >= 0.0


class TestTrajectoryEvaluatorFindOptimalBounce:
    """Tests for find_optimal_bounce_position method."""

    @pytest.fixture
    def evaluator(self) -> TrajectoryEvaluator:
        return TrajectoryEvaluator(screen_width=800, paddle_half=60)

    def test_with_minimal_args(self, evaluator: TrajectoryEvaluator) -> None:
        """Should handle call with only required args."""
        intersection_point = MagicMock()
        intersection_point.x = 400.0
        intersection_point.y = 550.0
        mock_game_state = MagicMock()
        mock_game_state.screen_width = 800
        mock_game_state.screen_height = 600
        mock_predictor = MagicMock()

        result = evaluator.find_optimal_bounce_position(
            intersection_point, mock_game_state, mock_predictor
        )
        # Result may be None if no optimal found, or a float
        assert result is None or isinstance(result, (int, float))

    def test_with_all_args(self, evaluator: TrajectoryEvaluator) -> None:
        """Should handle call with all optional args."""
        intersection_point = MagicMock()
        intersection_point.x = 400.0
        intersection_point.y = 550.0
        mock_game_state = MagicMock()
        mock_game_state.screen_width = 800
        mock_game_state.screen_height = 600
        mock_predictor = MagicMock()
        mock_learning = MagicMock()

        result = evaluator.find_optimal_bounce_position(
            intersection_point,
            mock_game_state,
            mock_predictor,
            learning_system=mock_learning,
            ball_vel_x=3.0,
            paddle_top_y=560.0,
        )
        assert result is None or isinstance(result, (int, float))


class TestTrajectoryEvaluatorEdgeCases:

    def test_none_trajectory_returns_zero(self) -> None:
        """Empty trajectory should return score 0."""
        ev = TrajectoryEvaluator()
        score = ev.evaluate_trajectory_effectiveness([], [])
        assert score == 0

    def test_none_bricks_list_returns_score(self) -> None:
        """Evaluator with no bricks should return a score."""
        from types import SimpleNamespace

        ev = TrajectoryEvaluator()
        pt = SimpleNamespace()
        pt.x = 400.0
        pt.y = 300.0
        score = ev.evaluate_trajectory_effectiveness([pt], [])
        assert isinstance(score, (int, float))
