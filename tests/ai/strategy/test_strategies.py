"""
Tests for PaddleMovementStrategy implementations (strategies.py).
"""

from unittest.mock import Mock

import pytest

from ai.strategy.strategies import (
    AggressiveStrategy,
    ConservativeStrategy,
    PaddleMovementStrategy,
)


class TestAggressiveStrategy:
    @pytest.fixture
    def strategy(self):
        return AggressiveStrategy()

    def test_no_state_returns_zero(self, strategy):
        assert strategy.calculate_movement(None) == 0

    def test_ball_falling_right_moves_right(self, strategy):
        gs = Mock()
        gs.ball_position.x = 500
        gs.ball_position.y = 400
        gs.ball_velocity.x = 5
        gs.ball_velocity.y = 3
        gs.paddle_position.x = 400
        gs.paddle_position.y = 550
        result = strategy.calculate_movement(gs)
        assert result == 1

    def test_ball_falling_left_moves_left(self, strategy):
        gs = Mock()
        gs.ball_position.x = 300
        gs.ball_position.y = 400
        gs.ball_velocity.x = -5
        gs.ball_velocity.y = 3
        gs.paddle_position.x = 400
        gs.paddle_position.y = 550
        result = strategy.calculate_movement(gs)
        assert result == -1

    def test_ball_moving_up_moves_to_center_right(self, strategy):
        gs = Mock()
        gs.ball_position.x = 500
        gs.ball_position.y = 100
        gs.ball_velocity.x = 5
        gs.ball_velocity.y = -3
        gs.paddle_position.x = 300
        gs.paddle_position.y = 550
        result = strategy.calculate_movement(gs)
        assert result == 1

    def test_ball_moving_up_moves_to_center_left(self, strategy):
        gs = Mock()
        gs.ball_position.x = 500
        gs.ball_position.y = 100
        gs.ball_velocity.x = 5
        gs.ball_velocity.y = -3
        gs.paddle_position.x = 500
        gs.paddle_position.y = 550
        result = strategy.calculate_movement(gs)
        assert result == -1


class TestConservativeStrategy:
    @pytest.fixture
    def strategy(self):
        return ConservativeStrategy()

    def test_no_state_returns_zero(self, strategy):
        assert strategy.calculate_movement(None) == 0

    def test_ball_falling_far_right_moves_right(self, strategy):
        gs = Mock()
        gs.ball_position.x = 500
        gs.ball_position.y = 400
        gs.ball_velocity.x = 5
        gs.ball_velocity.y = 3
        gs.paddle_position.x = 200
        gs.paddle_position.y = 550
        result = strategy.calculate_movement(gs)
        assert result == 1

    def test_ball_falling_in_center_follows_ball(self, strategy):
        gs = Mock()
        gs.ball_position.x = 500
        gs.ball_position.y = 400
        gs.ball_velocity.x = 5
        gs.ball_velocity.y = 3
        gs.paddle_position.x = 400
        gs.paddle_position.y = 550
        result = strategy.calculate_movement(gs)
        assert result == 1

    def test_ball_moving_up_returns_to_center_right(self, strategy):
        gs = Mock()
        gs.ball_position.x = 500
        gs.ball_position.y = 100
        gs.ball_velocity.x = 5
        gs.ball_velocity.y = -3
        gs.paddle_position.x = 300
        gs.paddle_position.y = 550
        result = strategy.calculate_movement(gs)
        assert result == 1

    def test_ball_moving_up_already_center_returns_zero(self, strategy):
        gs = Mock()
        gs.ball_position.x = 500
        gs.ball_position.y = 100
        gs.ball_velocity.x = 5
        gs.ball_velocity.y = -3
        gs.paddle_position.x = 400
        gs.paddle_position.y = 550
        result = strategy.calculate_movement(gs)
        assert result == 0


class TestAbstractBase:
    def test_cannot_instantiate_abstract(self):
        with pytest.raises(TypeError):
            PaddleMovementStrategy()
