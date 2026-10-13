"""
Tests for PaddleMovementStrategyBase (ai/strategy/paddle_movement_core.py).
"""

from unittest.mock import Mock

import pytest

from ai.strategy.paddle_movement_core import PaddleMovementStrategyBase


@pytest.fixture
def strategy():
    config = Mock()
    config.paddle.min_movement_distance = 5
    position_optimizer = Mock()
    learning_system = Mock()
    zone_handler = Mock()
    target_tracker = Mock()
    loop_prevention_system = {}
    smoothness_system = {}
    separation_zone_tracker = Mock()
    logger = Mock()
    log_paddle_movement = Mock()
    should_log_debug = Mock(return_value=False)

    return PaddleMovementStrategyBase(
        screen_width=800,
        screen_height=600,
        paddle_width=120,
        config=config,
        position_optimizer=position_optimizer,
        learning_system=learning_system,
        zone_handler=zone_handler,
        target_tracker=target_tracker,
        get_optimal_paddle_position_func=Mock(return_value=400),
        loop_prevention_system=loop_prevention_system,
        smoothness_system=smoothness_system,
        separation_zone_tracker=separation_zone_tracker,
        logger=logger,
        log_paddle_movement_func=log_paddle_movement,
        should_log_debug_func=should_log_debug,
    )


class TestPaddleMovementStrategyBaseInit:
    def test_init_sets_attributes(self, strategy):
        assert strategy.screen_width == 800
        assert strategy.screen_height == 600
        assert strategy.paddle_width == 120
        assert strategy._last_ball_position is None
        assert strategy._last_ball_velocity is None
        assert strategy.settings_manager is None

    def test_init_with_game_state(self):
        config = Mock()
        game_state = Mock()
        game_state.ball_position.x = 400
        game_state.ball_position.y = 300

        s = PaddleMovementStrategyBase(
            screen_width=800,
            screen_height=600,
            paddle_width=120,
            config=config,
            position_optimizer=Mock(),
            learning_system=Mock(),
            zone_handler=Mock(),
            target_tracker=Mock(),
            get_optimal_paddle_position_func=Mock(),
            loop_prevention_system={},
            smoothness_system={},
            separation_zone_tracker=Mock(),
            logger=Mock(),
            log_paddle_movement_func=Mock(),
            should_log_debug_func=Mock(),
            current_game_state=game_state,
        )
        assert s.current_game_state is game_state


class TestGetAdaptiveEarlyZoneStart:
    def test_high_speed(self, strategy):
        assert strategy._get_adaptive_early_zone_start(25, 300) == 100

    def test_medium_speed(self, strategy):
        assert strategy._get_adaptive_early_zone_start(15, 300) == 200

    def test_low_speed(self, strategy):
        assert strategy._get_adaptive_early_zone_start(10, 300) == 250

    def test_very_high_speed(self, strategy):
        assert strategy._get_adaptive_early_zone_start(30, 300) == 100


class TestDetectBrickBounce:
    def test_no_game_state(self, strategy):
        strategy.current_game_state = None
        assert strategy._detect_brick_bounce() is False

    def test_no_last_position(self, strategy):
        strategy.current_game_state = Mock()
        strategy._last_ball_position = None
        assert strategy._detect_brick_bounce() is False

    def test_near_ceiling_returns_false(self, strategy):
        gs = Mock()
        gs.ball_position.x = 400
        gs.ball_position.y = 20
        gs.ball_velocity.y = 5
        strategy.current_game_state = gs
        strategy._last_ball_position = Mock(x=400, y=25)
        strategy._last_ball_velocity = Mock(y=5)
        assert strategy._detect_brick_bounce() is False

    def test_direction_change_detects_bounce(self, strategy):
        gs = Mock()
        gs.ball_position.x = 400
        gs.ball_position.y = 200
        gs.ball_velocity.y = -3
        strategy.current_game_state = gs
        strategy._last_ball_position = Mock(x=400, y=205)
        strategy._last_ball_velocity = Mock(y=3)
        assert strategy._detect_brick_bounce() is True


class TestValidateState:
    def test_no_game_state_returns_false(self, strategy):
        strategy.current_game_state = None
        assert strategy._validate_state() is False

    def test_valid_state_returns_true(self, strategy):
        gs = Mock()
        gs.ball_velocity.y = 5
        strategy.current_game_state = gs
        assert strategy._validate_state() is True

    def test_zero_vel_y_logs_warning(self, strategy):
        gs = Mock()
        gs.ball_velocity.y = 0
        gs.paddle_position.x = 400
        strategy.current_game_state = gs
        assert strategy._validate_state() is True
        strategy._log_paddle_movement.assert_called_once()
