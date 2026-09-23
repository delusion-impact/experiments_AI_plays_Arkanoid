"""
Tests for ai/trajectory/brick_utils.py.

Покрывают векторную/скалярную проверку столкновений, широкофазный AABB-фильтр,
маску «живых» блоков и хеш раскладки блоков (кэш по состоянию).
"""

from typing import Any, List

import pytest

import ai.trajectory.brick_utils as brick_utils
from ai.trajectory.brick_utils import (
    BrickSimulation,
    bricks_signature,
    extract_brick_bounds,
)

RADIUS = 8.0


class RectBrick:
    """Блок с атрибутами pygame.Rect (left/right/top/bottom)."""

    def __init__(self, left: float, top: float, width: float, height: float):
        self.left = left
        self.right = left + width
        self.top = top
        self.bottom = top + height
        self.width = width
        self.height = height


class SimpleBrick:
    """Блок только с x/y/width/height (fallback-ветка extract_brick_bounds)."""

    def __init__(self, x: float, y: float, width: float, height: float):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class TestExtractBrickBounds:
    """Tests for extract_brick_bounds helper."""

    def test_empty(self) -> None:
        assert extract_brick_bounds([]) == []
        assert extract_brick_bounds(None) == []

    def test_rect_attributes(self) -> None:
        bounds = extract_brick_bounds([RectBrick(100, 50, 60, 20)])
        assert bounds == [(100.0, 160.0, 50.0, 70.0)]

    def test_fallback_attributes(self) -> None:
        bounds = extract_brick_bounds([SimpleBrick(10, 20, 30, 40)])
        assert bounds == [(10.0, 40.0, 20.0, 60.0)]


class TestBricksSignature:
    """Tests for bricks_signature (state-hash component)."""

    def test_empty_signature(self) -> None:
        assert bricks_signature([]) == "empty"

    def test_order_independent(self) -> None:
        first = [RectBrick(0, 0, 60, 20), RectBrick(60, 0, 60, 20)]
        second = [RectBrick(60, 0, 60, 20), RectBrick(0, 0, 60, 20)]
        assert bricks_signature(first) == bricks_signature(second)

    def test_differs_for_different_layout(self) -> None:
        first = [RectBrick(0, 0, 60, 20)]
        second = [RectBrick(120, 0, 60, 20)]
        assert bricks_signature(first) != bricks_signature(second)

    def test_differs_for_same_count(self) -> None:
        first = [RectBrick(0, 0, 60, 20), RectBrick(60, 0, 60, 20)]
        second = [RectBrick(0, 0, 60, 20), RectBrick(0, 30, 60, 20)]
        assert len(first) == len(second)
        assert bricks_signature(first) != bricks_signature(second)


class TestBrickSimulationBasics:
    """Basic behaviour of BrickSimulation."""

    def test_empty(self) -> None:
        sim = BrickSimulation([])
        assert sim.remaining == 0
        assert len(sim) == 0
        assert sim.hit_index(10, 10, RADIUS) == -1

    def test_hit_center(self) -> None:
        sim = BrickSimulation([RectBrick(100, 100, 60, 20)])
        assert sim.hit_index(130, 110, RADIUS) == 0

    def test_hit_by_corner_distance(self) -> None:
        sim = BrickSimulation([RectBrick(100, 100, 60, 20)])
        assert sim.hit_index(95, 95, RADIUS) == 0

    def test_miss_far_away(self) -> None:
        sim = BrickSimulation([RectBrick(100, 100, 60, 20)])
        assert sim.hit_index(500, 500, RADIUS) == -1

    def test_broad_phase_skips_above_bricks(self) -> None:
        sim = BrickSimulation([RectBrick(100, 100, 60, 20)])
        assert sim._x_min == 100.0
        assert sim.hit_index(130, 500, RADIUS) == -1

    def test_returns_first_index_in_order(self) -> None:
        sim = BrickSimulation(
            [RectBrick(100, 100, 60, 20), RectBrick(100, 100, 60, 20)]
        )
        assert sim.hit_index(130, 110, RADIUS) == 0

    def test_remove_marks_dead(self) -> None:
        sim = BrickSimulation([RectBrick(100, 100, 60, 20)])
        sim.remove(0)
        assert sim.remaining == 0
        assert sim.hit_index(130, 110, RADIUS) == -1

    def test_remove_is_idempotent(self) -> None:
        sim = BrickSimulation([RectBrick(100, 100, 60, 20)])
        sim.remove(0)
        sim.remove(0)
        assert sim.remaining == 0

    def test_bounds_contain_all_bricks(self) -> None:
        sim = BrickSimulation(
            [RectBrick(0, 0, 60, 20), RectBrick(700, 300, 60, 20)]
        )
        assert sim.hit_index(30, 10, RADIUS) == 0
        assert sim.hit_index(730, 310, RADIUS) == 1


class TestBrickSimulationPaths:
    """Скалярный и NumPy-путь должны давать идентичный результат."""

    @staticmethod
    def _bricks() -> List[Any]:
        return [
            RectBrick(0, 0, 60, 20),
            RectBrick(60, 0, 60, 20),
            RectBrick(0, 30, 60, 20),
            RectBrick(60, 30, 60, 20),
        ]

    @pytest.mark.parametrize(
        "point",
        [
            (30, 10),
            (90, 10),
            (30, 40),
            (90, 40),
            (-5, 5),
            (35, 55),
            (200, 200),
        ],
    )
    def test_scalar_and_vectorized_agree(
        self, monkeypatch: pytest.MonkeyPatch, point: Any
    ) -> None:
        x, y = point

        monkeypatch.setattr(brick_utils, "VECTORIZED_BRICK_THRESHOLD", 10**9)
        scalar = BrickSimulation(self._bricks()).hit_index(x, y, RADIUS)

        monkeypatch.setattr(brick_utils, "VECTORIZED_BRICK_THRESHOLD", 0)
        vectorized = BrickSimulation(self._bricks()).hit_index(x, y, RADIUS)

        assert scalar == vectorized

    def test_vectorized_respects_removed_bricks(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(brick_utils, "VECTORIZED_BRICK_THRESHOLD", 0)
        sim = BrickSimulation(self._bricks())
        sim.remove(0)
        # Точка (30, 10) раньше попадала в блок 0, теперь его нет.
        assert sim.hit_index(30, 10, RADIUS) == -1
