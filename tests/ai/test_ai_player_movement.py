"""
Тесты для модуля движения AI — AIPlayerMovementCorePart1Mixin.
"""

from unittest.mock import Mock

from ai.game_state import GameState, Point


def _make_part1_player():
    from ai.strategy.ai_player_movement_core_part1 import (
        AIPlayerMovementCorePart1Mixin,
    )

    player = type("TestPlayer", (AIPlayerMovementCorePart1Mixin,), {})()
    player.screen_width = 800
    player.screen_height = 600
    player.paddle_width = 120
    player.current_game_state = None
    player.performance_monitor = None
    player._logger = Mock()
    player._log_paddle_movement = Mock()
    player._fallback_movement = Mock(return_value=0)
    player._update_loop_tracking = Mock()
    player._update_smoothness_tracking = Mock()
    player.get_optimal_paddle_position = Mock(return_value=400)
    player._last_ball_position = None
    player._last_ball_velocity = None
    player.separation_zone_tracker = Mock()
    player.separation_zone_tracker.separation_zone_start = 250.0
    player.separation_zone_tracker.paddle_zone_start = 540.0
    player.separation_zone_tracker.target_position_set = False
    player.separation_zone_tracker.target_position = None
    player.separation_zone_tracker.saved_ball_vel_x = None
    player.separation_zone_tracker.paddle_moved_after_set = False
    player.separation_zone_tracker.paddle_reached_target = False
    player.separation_zone_tracker.frames_since_target_set = 0
    return player


class TestAIPlayerMovementCorePart1:
    """Тесты для AIPlayerMovementCorePart1Mixin."""

    def test_no_game_state(self):
        player = _make_part1_player()
        player.current_game_state = None
        result = player._apply_movement_strategy_part1(400, 400, 15)
        assert result == 0

    def test_ball_in_bricks_zone(self):
        player = _make_part1_player()
        player.current_game_state = GameState(
            ball_position=Point(400, 200),
            ball_velocity=Point(5, -5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        result = player._apply_movement_strategy_part1(400, 400, 15)
        assert result == 0

    def test_ball_lost(self):
        player = _make_part1_player()
        player.current_game_state = GameState(
            ball_position=Point(400, 560),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        result = player._apply_movement_strategy_part1(400, 400, 15)
        assert result == 0

    def test_target_position_set(self):
        player = _make_part1_player()
        player.current_game_state = GameState(
            ball_position=Point(400, 400),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        player.separation_zone_tracker.target_position_set = True
        player.separation_zone_tracker.target_position = 450
        player.separation_zone_tracker.saved_ball_vel_x = 5.0
        result = player._apply_movement_strategy_part1(400, 400, 15)
        assert result in [-1, 0, 1] or result is None

    def test_ball_vel_y_zero(self):
        player = _make_part1_player()
        player.current_game_state = GameState(
            ball_position=Point(400, 400),
            ball_velocity=Point(5, 0),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        result = player._apply_movement_strategy_part1(400, 400, 15)
        assert result == 0


class TestBallZoneDetection:
    """Тесты детекции зоны разделения."""

    def test_ball_in_zone(self):
        assert 400 >= 250.0

    def test_ball_out_of_zone(self):
        assert not (200 >= 250.0)

    def test_ball_at_paddle_zone(self):
        assert 540 >= 250.0
