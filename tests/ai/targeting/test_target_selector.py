"""
Тесты для TargetSelector
Модуль: ai/targeting/target_selector.py
Приоритет: 🔴 ОЧЕНЬ ВЫСОКИЙ
Текущее покрытие: 7.17%
"""

import math
from dataclasses import dataclass
from unittest.mock import Mock

import pytest

from ai.game_state import Point
from ai.targeting.target_selector import TargetSelector


@dataclass
class MockPosition:
    x: float
    y: float


@dataclass
class MockBrick:
    x: float = 400
    y: float = 100
    width: float = 60
    height: float = 20


@dataclass
class MockGameState:
    ball_position: MockPosition
    ball_velocity: MockPosition
    paddle_position: MockPosition
    remaining_bricks: list[MockBrick]


class TestTargetSelector:
    """Тесты для селектора целевых кирпичей"""

    @pytest.fixture
    def selector(self) -> TargetSelector:
        config = Mock()
        config.ball.radius = 8
        config.brick.default_width = 60
        config.paddle.width = 120
        config.recent_targets_max = 5

        trajectory_predictor = Mock()
        targeting_system = Mock()
        targeting_system.visible_targets = []
        targeting_system.recent_target_positions = []
        targeting_system.hit_patterns = {}

        return TargetSelector(
            screen_width=800,
            screen_height=600,
            config=config,
            trajectory_predictor=trajectory_predictor,
            targeting_system=targeting_system,
        )

    # -------------------------------------------------------------------------
    # Тесты для метода find_best_target_brick
    # -------------------------------------------------------------------------

    def test_find_best_target_brick_no_bricks(self, selector):
        """Тест: нет оставшихся кирпичей - возвращается None"""
        game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
            remaining_bricks=[],
        )

        result = selector.find_best_target_brick(game_state, 500, 400)
        assert result is None

    def test_find_best_target_brick_late_game(self, selector):
        """Тест: <=15 кирпичей - используется стратегия максимизации разрушений"""
        bricks = [MockBrick(x=i * 60) for i in range(10)]
        game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
            remaining_bricks=bricks,
        )

        selector.find_optimal_angle_for_max_destruction = Mock(
            return_value=bricks[5]
        )

        result = selector.find_best_target_brick(game_state, 500, 400)
        assert result == bricks[5]
        selector.find_optimal_angle_for_max_destruction.assert_called_once()

    # -------------------------------------------------------------------------
    # Тесты для метода count_bricks_in_trajectory
    # -------------------------------------------------------------------------

    def test_count_bricks_in_trajectory_empty(self, selector):
        """Тест: пустая траектория или нет кирпичей - возвращается 0"""
        assert selector.count_bricks_in_trajectory([], []) == 0
        assert selector.count_bricks_in_trajectory([Point(400, 200)], []) == 0
        assert selector.count_bricks_in_trajectory([], [MockBrick()]) == 0

    def test_count_bricks_in_trajectory_single_hit(self, selector):
        """Тест: один кирпич в траектории"""
        trajectory = [Point(400, 100), Point(400, 110), Point(400, 120)]
        bricks = [MockBrick(x=370, y=100)]

        count = selector.count_bricks_in_trajectory(trajectory, bricks)
        assert count == 3

    def test_count_bricks_in_trajectory_multiple_hits(self, selector):
        """Тест: несколько кирпичей в траектории"""
        trajectory = [Point(200, 100), Point(400, 100), Point(600, 100)]
        bricks = [
            MockBrick(x=170, y=100),
            MockBrick(x=370, y=100),
            MockBrick(x=570, y=100),
        ]

        count = selector.count_bricks_in_trajectory(trajectory, bricks)
        assert count == 3

    # -------------------------------------------------------------------------
    # Тесты для метода find_first_brick_in_trajectory
    # -------------------------------------------------------------------------

    def test_find_first_brick_in_trajectory_empty(self, selector):
        """Тест: пустая траектория - возвращается None"""
        assert (
            selector.find_first_brick_in_trajectory([], [MockBrick()]) is None
        )

    def test_find_first_brick_in_trajectory_single_hit(self, selector):
        """Тест: находит первый кирпич в траектории"""
        trajectory = [Point(400, 300), Point(400, 200), Point(400, 100)]
        bricks = [MockBrick(x=370, y=100)]

        result = selector.find_first_brick_in_trajectory(trajectory, bricks)
        assert result == bricks[0]

    # -------------------------------------------------------------------------
    # Тесты для метода find_best_target_for_few_bricks
    # -------------------------------------------------------------------------

    def test_find_best_target_for_few_bricks_empty(self, selector):
        """Тест: нет кирпичей - возвращается None"""
        assert (
            selector.find_best_target_for_few_bricks([], 500, 400, None)
            is None
        )

    def test_find_best_target_for_few_bricks_single_brick(self, selector):
        """Тест: один кирпич - возвращается он сразу"""
        brick = MockBrick()
        result = selector.find_best_target_for_few_bricks(
            [brick], 500, 400, None
        )
        assert result == brick

    def test_find_best_target_for_few_bricks_two_bricks(self, selector):
        """Тест: два кирпича - выбирается нижний"""
        brick1 = MockBrick(y=150)
        brick2 = MockBrick(y=100)

        game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
            remaining_bricks=[brick1, brick2],
        )

        result = selector.find_best_target_for_few_bricks(
            [brick1, brick2], 500, 400, game_state
        )
        assert result == brick2  # Нижний кирпич имеет приоритет

    # -------------------------------------------------------------------------
    # Тесты для метода _predict_exact_landing_position
    # -------------------------------------------------------------------------

    def test_predict_exact_landing_position_ball_moving_up(self, selector):
        """Тест: мяч летит вверх - возвращается текущая позиция"""
        game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(0, -5),
            paddle_position=MockPosition(400, 500),
            remaining_bricks=[],
        )

        result = selector._predict_exact_landing_position(game_state)
        assert result == 400

    def test_predict_exact_landing_position_no_wall_bounce(self, selector):
        """Тест: прямой полет без отскоков от стен"""
        game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(2, 5),
            paddle_position=MockPosition(400, 500),
            remaining_bricks=[],
        )

        result = selector._predict_exact_landing_position(game_state)
        assert math.isclose(result, 480, abs_tol=1)

    def test_predict_exact_landing_position_with_wall_bounce(self, selector):
        """Тест: полет с отскоком от правой стены"""
        game_state = MockGameState(
            ball_position=MockPosition(700, 300),
            ball_velocity=MockPosition(10, 5),
            paddle_position=MockPosition(400, 500),
            remaining_bricks=[],
        )

        result = selector._predict_exact_landing_position(game_state)
        assert 0 < result < 800
