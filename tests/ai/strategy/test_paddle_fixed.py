"""
Tests for PaddleFixedTargetHandler (ai/strategy/paddle_fixed.py).
"""

from unittest.mock import Mock

import pytest

from ai.strategy.paddle_fixed import PaddleFixedTargetHandler


class TestPaddleFixedTargetHandler:
    """Tests for fixed target handling. Internal methods are mocked."""

    @pytest.fixture
    def handler(self):
        h = PaddleFixedTargetHandler()
        h.target_tracker = Mock()
        h.current_game_state = None
        h._detect_brick_bounce = Mock(return_value=False)
        h._logger = Mock()
        h._log_paddle_movement = Mock()
        h._predict_exact_landing_position = Mock(return_value=400.0)
        h.screen_width = 800
        h.separation_zone_tracker = Mock()
        h.separation_zone_tracker.target_position_set = False
        h.loop_prevention_system = {"emergency_loop_exit": False}
        h._check_brick_bounce_and_reset = Mock(return_value=False)
        h._check_direction_change_and_reset = Mock(return_value=False)
        h._update_ball_velocity_tracking = Mock()
        h._get_predicted_landing_x = Mock(return_value=400.0)
        h._should_protect_current_target = Mock(return_value=False)
        h._clamp_paddle_position = Mock(return_value=400)
        h._check_wall_bounce_and_reset = Mock(return_value=False)
        h._check_brick_bounce_immediate_and_reset = Mock(return_value=False)
        h._calculate_movement_to_target = Mock(return_value=0)
        return h

    def test_no_target_set_returns_none(self, handler):
        handler.target_tracker.is_target_set = Mock(return_value=False)
        result = handler.handle_fixed_target(
            400,
            6,
            300,
            5,
            {"separation_zone_start": 250, "paddle_zone_start": 450},
        )
        assert result is None

    def test_no_game_state_returns_none(self, handler):
        handler.current_game_state = None
        handler.target_tracker.is_target_set = Mock(return_value=True)
        result = handler.handle_fixed_target(
            400,
            6,
            300,
            5,
            {"separation_zone_start": 250, "paddle_zone_start": 450},
        )
        assert result is None

    def test_ball_lost_returns_none(self, handler):
        gs = Mock()
        gs.paddle_position.y = 500
        handler.current_game_state = gs
        handler.target_tracker.is_target_set = Mock(return_value=True)
        result = handler.handle_fixed_target(
            400,
            6,
            600,
            5,
            {"separation_zone_start": 250, "paddle_zone_start": 450},
        )
        assert result is None

    def test_ball_in_separation_zone(self, handler):
        gs = Mock()
        gs.paddle_position.y = 500
        gs.paddle_position.x = 400
        gs.ball_position.x = 400
        handler.current_game_state = gs
        handler.target_tracker.is_target_set = Mock(return_value=True)
        handler.target_tracker.get_target_position = Mock(return_value=400)
        result = handler.handle_fixed_target(
            400,
            6,
            300,
            5,
            {"separation_zone_start": 250, "paddle_zone_start": 450},
        )
        assert result is not None

    def test_movement_to_target_called(self, handler):
        gs = Mock()
        gs.paddle_position.y = 500
        gs.paddle_position.x = 400
        gs.ball_position.x = 400
        handler.current_game_state = gs
        handler.target_tracker.is_target_set = Mock(return_value=True)
        handler.target_tracker.get_target_position = Mock(return_value=400)
        handler.handle_fixed_target(
            400,
            6,
            300,
            5,
            {"separation_zone_start": 250, "paddle_zone_start": 450},
        )
        handler._calculate_movement_to_target.assert_called_once()
