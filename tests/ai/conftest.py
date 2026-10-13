"""
Shared test fixtures and mock classes for AI tests.
"""

from unittest.mock import Mock


def create_base_mock_player(mixin_class, **extra_attrs):
    """Creates a minimal mock AIPlayer with common baseline attributes."""
    player = type("TestPlayer", (mixin_class,), {})()
    player.screen_width = 800
    player.screen_height = 600
    player.paddle_width = 120
    player.current_game_state = None
    player._logger = Mock()
    for key, value in extra_attrs.items():
        setattr(player, key, value)
    return player


class MockPosition:
    """Mock for 2D position used across multiple test files."""

    x: float
    y: float

    def __init__(self, x: float = 0, y: float = 0):
        self.x = x
        self.y = y
