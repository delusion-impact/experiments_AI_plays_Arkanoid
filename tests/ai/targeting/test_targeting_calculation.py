"""
Tests for AIPlayerTargetingCalculationMixin (targeting_calculation.py).
"""

from unittest.mock import MagicMock, Mock

import pytest

from ai.targeting.targeting_calculation import (
    AIPlayerTargetingCalculationMixin,
)


class TestAIPlayerTargetingCalculationMixin:
    """Tests for the targeting calculation mixin."""

    @pytest.fixture
    def player(self):
        from types import SimpleNamespace

        from tests.ai.conftest import create_base_mock_player

        config = SimpleNamespace()
        config.brick = SimpleNamespace()
        config.brick.default_width = 60
        config.brick.default_height = 30
        config.recent_targets_max = 5

        p = create_base_mock_player(
            AIPlayerTargetingCalculationMixin,
            config=config,
            targeting_system=MagicMock(),
        )
        p._logger = Mock()
        p._find_optimal_angle_for_max_destruction = Mock(return_value=None)
        p._detect_corridors = Mock(return_value=None)
        p._find_best_target_for_few_bricks = Mock(return_value=None)
        p.targeting_system.hit_patterns = {}

        # Mock game state with remaining bricks
        gs = Mock()
        gs.ball_position.x = 400
        gs.ball_position.y = 300
        gs.ball_velocity.y = 5
        gs.paddle_position.y = 500
        gs.paddle_position.x = 400

        gs.remaining_bricks = [self._make_brick(200, 100)]

        p.current_game_state = gs
        return p

    def _make_brick(self, x, y, w=60, h=30):
        from types import SimpleNamespace

        return SimpleNamespace(x=x, y=y, width=w, height=h)

    def test_find_best_target_brick_no_state(self, player):
        player.current_game_state = None
        assert player._find_best_target_brick() is None

    def test_find_best_target_brick_no_bricks(self, player):
        player.current_game_state.remaining_bricks = []
        assert player._find_best_target_brick() is None

    def test_find_best_target_brick_few_bricks(self, player):
        player.current_game_state.remaining_bricks = [
            self._make_brick(200, 100),
        ]
        player._find_optimal_angle_for_max_destruction = Mock(
            return_value="test_brick"
        )
        result = player._find_best_target_brick()
        assert result == "test_brick"

    def test_find_best_target_brick_visible_targets(self, player):
        brick = self._make_brick(200, 100)

        player.current_game_state.remaining_bricks = [
            self._make_brick(0, 100) for _ in range(20)
        ]
        player.targeting_system.visible_targets = [
            {"brick": brick, "key": "test_key"}
        ]
        player.targeting_system.recent_target_positions = []
        player.targeting_system.hit_patterns = {}

        result = player._find_best_target_brick()
        assert result is brick

    def test_find_best_target_brick_no_visible_fallback(self, player):
        player.current_game_state.remaining_bricks = [
            self._make_brick(0, 100) for _ in range(20)
        ]
        player.targeting_system.visible_targets = []

        result = player._find_best_target_brick()
        assert result is not None

    def test_detect_corridors_no_state(self, player):
        player.current_game_state = None
        assert player._detect_corridors() is None

    def test_detect_corridors_no_bricks(self, player):
        player.current_game_state.remaining_bricks = []
        assert player._detect_corridors() is None

    def test_detect_corridors_few_bricks(self, player):
        player.current_game_state.remaining_bricks = [Mock(x=200, y=100)]
        assert player._detect_corridors() is None

    def test_detect_corridors_too_few_returns_none(self, player):
        player.current_game_state.remaining_bricks = [
            self._make_brick(0, 0),
        ]
        assert player._detect_corridors() is None

    def test_detect_corridors_same_row_returns_none(self, player):
        player.current_game_state.remaining_bricks = [
            self._make_brick(0, 0),
            self._make_brick(200, 0),
        ]
        assert player._detect_corridors() is None

    def test_find_corridor_edge_brick_no_state(self, player):
        assert player._find_corridor_edge_brick({"corridors": []}) is None

    def test_find_corridor_edge_brick_with_corridor(self, player):
        bricks = [
            self._make_brick(0, 100),
            self._make_brick(200, 100),
        ]
        player.current_game_state.remaining_bricks = bricks

        corridor_info = {
            "corridors": [
                {"start": 60, "end": 200, "width": 140, "center": 130},
            ]
        }
        result = player._find_corridor_edge_brick(corridor_info)
        assert result is not None
