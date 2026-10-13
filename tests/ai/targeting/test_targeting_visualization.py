"""
Tests for targeting visualization (targeting_visualization.py).
"""

from unittest.mock import Mock, patch

import pytest


@pytest.fixture(autouse=True)
def patch_pygame():
    with patch("ai.targeting.targeting_visualization.pygame") as mock_pg:
        mock_pg.draw = Mock()
        mock_pg.draw.circle = Mock()
        mock_pg.draw.line = Mock()
        mock_pg.font = Mock()
        mock_pg.font.Font = Mock()
        yield mock_pg


class TestDrawArrow:
    def test_no_pygame_no_crash(self):
        from ai.targeting.targeting_visualization import _draw_arrow

        with patch("ai.targeting.targeting_visualization.pygame", None):
            result = _draw_arrow(None, (0, 0), (100, 100), (255, 0, 0))
            assert result is None


class TestDrawTargetingVectors:
    def test_no_screen_no_crash(self):
        from ai.targeting.targeting_visualization import draw_targeting_vectors

        draw_targeting_vectors(None, 400, 500, [])

    def test_empty_bricks(self):
        from ai.targeting.targeting_visualization import draw_targeting_vectors

        draw_targeting_vectors(Mock(), 400, 500, [])
        from ai.targeting.targeting_visualization import pygame

        pygame.draw.circle.assert_called_once()

    def test_with_bricks(self):
        from ai.targeting.targeting_visualization import (
            draw_targeting_vectors,
            pygame,
        )

        bricks = [
            Mock(x=100, y=200, width=60, height=30),
            Mock(x=300, y=200, width=60, height=30),
        ]
        draw_targeting_vectors(Mock(), 400, 500, bricks)
        pygame.draw.circle.assert_called()

    def test_with_target_brick(self):
        from ai.targeting.targeting_visualization import (
            draw_targeting_vectors,
            pygame,
        )

        target = Mock(x=100, y=200, width=60, height=30)
        bricks = [target, Mock(x=300, y=200, width=60, height=30)]
        draw_targeting_vectors(Mock(), 400, 500, bricks, target_brick=target)
        pygame.draw.circle.assert_called()

    def test_with_bounce_angle(self):
        from ai.targeting.targeting_visualization import (
            draw_targeting_vectors,
            pygame,
        )

        bricks = [Mock(x=100, y=200, width=60, height=30)]
        draw_targeting_vectors(
            Mock(), 400, 500, bricks, target_bounce_angle=0.5
        )
        pygame.draw.circle.assert_called()
