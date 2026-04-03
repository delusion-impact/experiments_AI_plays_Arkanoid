"""
Тесты для PositionCalculator
Модуль: ai/targeting/position_calculator.py
Приоритет: 🔴 ОЧЕНЬ ВЫСОКИЙ
Текущее покрытие: 5.69%
"""
import pytest
import math
from unittest.mock import Mock, MagicMock
from dataclasses import dataclass

from ai.targeting.position_calculator import PositionCalculator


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


class TestPositionCalculator:
    """Тесты для калькулятора позиций платформы"""

    @pytest.fixture
    def calculator(self) -> PositionCalculator:
        config = Mock()
        config.ball.radius = 8
        config.brick.default_width = 60

        trajectory_predictor = Mock()
        targeting_system = Mock()
        targeting_system.hit_patterns = {}

        return PositionCalculator(
            screen_width=800,
            screen_height=600,
            paddle_width=120,
            config=config,
            trajectory_predictor=trajectory_predictor,
            targeting_system=targeting_system
        )

    # -------------------------------------------------------------------------
    # Тесты для метода _ensure_safe_paddle_position
    # -------------------------------------------------------------------------

    def test_ensure_safe_paddle_position_no_adjustment_needed(self, calculator):
        """Тест: позиция безопасная - корректировка не требуется"""
        result = calculator._ensure_safe_paddle_position(
            paddle_center_x=400,
            landing_x=400,
            paddle_half_width=60
        )

        assert result == 400

    def test_ensure_safe_paddle_position_adjust_left_edge(self, calculator):
        """Тест: мяч слишком близко к левому краю - сдвиг платформы вправо"""
        result = calculator._ensure_safe_paddle_position(
            paddle_center_x=400,
            landing_x=350,  # 10px от левого края (меньше 25px)
            paddle_half_width=60
        )

        assert result > 400

    def test_ensure_safe_paddle_position_adjust_right_edge(self, calculator):
        """Тест: мяч слишком близко к правому краю - сдвиг платформы влево"""
        result = calculator._ensure_safe_paddle_position(
            paddle_center_x=400,
            landing_x=450,  # 10px от правого края (меньше 25px)
            paddle_half_width=60
        )

        assert result < 400

    def test_ensure_safe_paddle_position_limits_screen_boundaries(self, calculator):
        """Тест: позиция ограничена границами экрана"""
        result_left = calculator._ensure_safe_paddle_position(
            paddle_center_x=10,
            landing_x=10,
            paddle_half_width=60
        )

        result_right = calculator._ensure_safe_paddle_position(
            paddle_center_x=790,
            landing_x=790,
            paddle_half_width=60
        )

        assert result_left > 60
        assert result_right < 740

    # -------------------------------------------------------------------------
    # Тесты для метода calculate_optimal_offset
    # -------------------------------------------------------------------------

    def test_calculate_optimal_offset_no_target_brick(self, calculator):
        """Тест: отсутствует целевой кирпич - возвращается 0.0"""
        game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
            remaining_bricks=[MockBrick()]
        )

        result = calculator.calculate_optimal_offset(
            landing_x=400,
            target_brick=None,
            game_state=game_state
        )

        assert result == 0.0

    def test_calculate_optimal_offset_single_brick(self, calculator):
        """Тест: расчет смещения когда остался один кирпич"""
        game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
            remaining_bricks=[MockBrick()]
        )

        result = calculator.calculate_optimal_offset(
            landing_x=400,
            target_brick=MockBrick(),
            game_state=game_state
        )

        assert isinstance(result, float)
        assert -1.5 <= result <= 1.5

    def test_calculate_optimal_offset_multiple_bricks(self, calculator):
        """Тест: расчет смещения при нескольких оставшихся кирпичах"""
        bricks = [MockBrick(x=200), MockBrick(x=400), MockBrick(x=600)]
        game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(2, 5),
            paddle_position=MockPosition(400, 500),
            remaining_bricks=bricks
        )

        result = calculator.calculate_optimal_offset(
            landing_x=400,
            target_brick=MockBrick(x=500),
            game_state=game_state
        )

        assert isinstance(result, float)
        assert -1.0 <= result <= 1.0
        assert result > 0  # Кирпич справа - смещение должно быть положительным

    # -------------------------------------------------------------------------
    # Тесты для метода adjust_offset_from_history
    # -------------------------------------------------------------------------

    def test_adjust_offset_from_history_no_pattern(self, calculator):
        """Тест: нет истории попаданий - возвращается исходное смещение"""
        result = calculator.adjust_offset_from_history(0.5, MockBrick())
        assert result == 0.5

    def test_adjust_offset_from_history_with_pattern(self, calculator):
        """Тест: корректировка смещения по истории успешных попаданий"""
        calculator.targeting_system.hit_patterns["6_3"] = {
            "successful_offsets": [0.7, 0.8, 0.9]
        }

        result = calculator.adjust_offset_from_history(0.5, MockBrick(x=360, y=90))
        assert result > 0.5
        assert result < 0.9

    # -------------------------------------------------------------------------
    # Тесты для метода calculate_precise_position_for_few_bricks
    # -------------------------------------------------------------------------

    def test_calculate_precise_position_no_bricks(self, calculator):
        """Тест: нет оставшихся кирпичей - возвращается None"""
        game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
            remaining_bricks=[]
        )

        result = calculator.calculate_precise_position_for_few_bricks(400, game_state)
        assert result is None

    def test_calculate_precise_position_too_many_bricks(self, calculator):
        """Тест: более 10 кирпичей - возвращается None"""
        bricks = [MockBrick(x=i*60) for i in range(15)]
        game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
            remaining_bricks=bricks
        )

        result = calculator.calculate_precise_position_for_few_bricks(400, game_state)
        assert result is None

    # -------------------------------------------------------------------------
    # Тесты для метода calculate_position_with_target_brick
    # -------------------------------------------------------------------------

    def test_calculate_position_with_target_brick_no_target(self, calculator):
        """Тест: отсутствует целевой кирпич - возвращается None"""
        result = calculator.calculate_position_with_target_brick(
            landing_x=400,
            target_brick=None,
            game_state=Mock(),
            zones={}
        )

        assert result is None

    # -------------------------------------------------------------------------
    # Тесты для метода calculate_position_for_max_destruction
    # -------------------------------------------------------------------------

    def test_calculate_position_for_max_destruction_no_game_state(self, calculator):
        """Тест: нет состояния игры - возвращается None"""
        result = calculator.calculate_position_for_max_destruction(400, None)
        assert result is None
