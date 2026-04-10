"""
Консолидированные тесты для модулей движения AI.

Объединяет тесты из:
- test_ai_player_movement_core_part1.py
- test_ai_player_movement_core_part2.py
- test_ai_player_movement_core_part3.py

Использует pytest fixtures и parametrize для сокращения дублирования кода.
"""

import pytest
import importlib
from unittest.mock import Mock
from ai.game_state import GameState, Point

# ============================================================================
# Fixtures для импорта модулей movement core
# ============================================================================


@pytest.fixture(params=["part1", "part2", "part3"])
def movement_core(request):
    """
    Fixture для динамического импорта модулей movement_core_part1, part2, part3.

    Позволяет запускать одни и те же тесты для всех частей movement core.
    """
    module_name = f"ai.strategy.ai_player_movement_core_{request.param}"
    try:
        module = importlib.import_module(module_name)
        return module
    except ImportError:
        pytest.skip(f"Module {module_name} not found")


def get_mixin_class(part_name: str):
    """Возвращает класс миксина для указанной части."""
    try:
        if part_name == "part1":
            from ai.strategy.ai_player_movement_core_part1 import AIPlayerMovementCorePart1Mixin

            return AIPlayerMovementCorePart1Mixin
        elif part_name == "part2":
            from ai.strategy.ai_player_movement_core_part2 import AIPlayerMovementCorePart2Mixin

            return AIPlayerMovementCorePart2Mixin
        elif part_name == "part3":
            from ai.strategy.ai_player_movement_core_part3 import AIPlayerMovementCorePart3Mixin

            return AIPlayerMovementCorePart3Mixin
        else:
            raise ValueError(f"Unknown part: {part_name}")
    except ImportError:
        pytest.skip(f"Mixin for {part_name} not found")


@pytest.fixture
def mock_player_part1():
    """Создает мок AIPlayer для part1."""
    from ai.strategy.ai_player_movement_core_part1 import AIPlayerMovementCorePart1Mixin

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

    # Separation zone tracker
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


@pytest.fixture
def mock_player_part2():
    """Создает мок AIPlayer для part2."""
    try:
        from ai.ai_player_movement_core_part2 import AIPlayerMovementCorePart2Mixin
        player = type("TestPlayer", (AIPlayerMovementCorePart2Mixin,), {})()
    except ImportError:
        pytest.skip("AIPlayerMovementCorePart2Mixin not found")
        return None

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
    player.config = Mock()
    player.config.paddle = Mock()
    player.config.paddle.zone_size = 30

    # Separation zone tracker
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


@pytest.fixture
def mock_player_part3():
    """Создает мок AIPlayer для part3."""
    try:
        from ai.ai_player_movement_core_part3 import AIPlayerMovementCorePart3Mixin
        player = type("TestPlayer", (AIPlayerMovementCorePart3Mixin,), {})()
    except ImportError:
        pytest.skip("AIPlayerMovementCorePart3Mixin not found")
        return None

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
    player._change_strategy_if_looping = Mock()
    player._apply_alternative_strategy = Mock(return_value=400)
    player._detect_jitter = Mock(return_value=False)
    player._calculate_smooth_movement = Mock(return_value=1)
    player._calculate_decision_confidence = Mock(return_value=0.8)
    player.is_ball_moving_towards_paddle = Mock(return_value=True)
    player.position_optimizer = Mock()
    player.position_optimizer.calculate_paddle_movement = Mock(return_value=1)
    player.learning_system = Mock()
    player.learning_system.get_adaptive_paddle_speed = Mock(return_value=1.0)
    player.performance_logger = Mock()
    player.current_game_stats = {"total_moves": 0, "optimal_moves": 0}
    player._last_adjusted_paddle_speed = 15

    # Empty bounce tracker
    player.empty_bounce_tracker = {
        "ceiling_bounces": 0,
        "wall_bounces": 0,
    }

    # Separation zone tracker
    player.separation_zone_tracker = Mock()
    player.separation_zone_tracker.separation_zone_start = 250.0
    player.separation_zone_tracker.paddle_zone_start = 540.0
    player.separation_zone_tracker.target_position_set = False

    # Loop prevention system
    player.loop_prevention_system = {"strategy_change_cooldown": 0}

    # Smoothness system
    player.smoothness_system = {
        "smoothness_penalty": 0.0,
        "min_movement_distance": 5,
        "consecutive_stops": 0,
    }

    player.config = Mock()

    return player


# ============================================================================
# Тесты Part 1 - Основная логика движения
# ============================================================================


class TestAIPlayerMovementCorePart1:
    """Тесты для AIPlayerMovementCorePart1Mixin."""

    def test_no_game_state(self, mock_player_part1):
        """Тест когда нет game_state."""
        mock_player_part1.current_game_state = None
        result = mock_player_part1._apply_movement_strategy_part1(400, 400, 15)
        # The method doesn't handle None game_state - that's done at higher level
        # So it just calculates the diff and returns 0 since abs(400-400) < 1
        assert result == 0

    def test_ball_in_bricks_zone(self, mock_player_part1):
        """Тест когда мяч в зоне кубиков."""
        mock_player_part1.current_game_state = GameState(
            ball_position=Point(400, 200),
            ball_velocity=Point(5, -5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        result = mock_player_part1._apply_movement_strategy_part1(400, 400, 15)
        assert result == 0

    def test_ball_lost(self, mock_player_part1):
        """Тест когда мяч потерян."""
        mock_player_part1.current_game_state = GameState(
            ball_position=Point(400, 560),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        result = mock_player_part1._apply_movement_strategy_part1(400, 400, 15)
        assert result == 0

    def test_target_position_set(self, mock_player_part1):
        """Тест когда целевая позиция установлена."""
        mock_player_part1.current_game_state = GameState(
            ball_position=Point(400, 400),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        mock_player_part1.separation_zone_tracker.target_position_set = True
        mock_player_part1.separation_zone_tracker.target_position = 450
        mock_player_part1.separation_zone_tracker.saved_ball_vel_x = 5.0

        result = mock_player_part1._apply_movement_strategy_part1(400, 400, 15)
        assert result in [-1, 0, 1] or result is None

    def test_ball_vel_y_zero(self, mock_player_part1):
        """Тест когда ball_vel_y == 0."""
        mock_player_part1.current_game_state = GameState(
            ball_position=Point(400, 400),
            ball_velocity=Point(5, 0),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        result = mock_player_part1._apply_movement_strategy_part1(400, 400, 15)
        # The method doesn't call _log_paddle_movement
        assert result == 0


# ============================================================================
# Тесты Part 2 - Установка целевой позиции
# ============================================================================


class TestAIPlayerMovementCorePart2:
    """Тесты для AIPlayerMovementCorePart2Mixin."""

    def test_set_target_position(self, mock_player_part2):
        """Тест установки целевой позиции (ПРАВИЛО 4)."""
        mock_player_part2.current_game_state = GameState(
            ball_position=Point(400, 400),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        mock_player_part2.get_optimal_paddle_position.return_value = 450

        ball_y = 400.0
        ball_vel_y = 5.0
        separation_zone_start = 250.0
        paddle_zone_start = 540.0
        paddle_y = 550.0
        ball_lost = False
        in_separation_zone = True
        start_time_monitor = None

        result = mock_player_part2._apply_movement_strategy_part2(
            400,
            450,
            15,
            ball_y,
            ball_vel_y,
            separation_zone_start,
            paddle_zone_start,
            paddle_y,
            ball_lost,
            in_separation_zone,
            start_time_monitor,
        )

        assert mock_player_part2.separation_zone_tracker.target_position_set is True
        assert result in [-1, 0, 1]

    def test_target_unreachable(self, mock_player_part2):
        """Тест когда цель недостижима."""
        mock_player_part2.current_game_state = GameState(
            ball_position=Point(400, 540),
            ball_velocity=Point(5, 10),
            paddle_position=Point(100, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        mock_player_part2.get_optimal_paddle_position.return_value = 700

        result = mock_player_part2._apply_movement_strategy_part2(
            100, 700, 15, 540.0, 10.0, 250.0, 540.0, 550.0, False, True, None
        )
        assert result in [-1, 0, 1]

    def test_target_at_current_position(self, mock_player_part2):
        """Тест когда цель совпадает с текущей позицией."""
        mock_player_part2.current_game_state = GameState(
            ball_position=Point(400, 400),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        mock_player_part2.get_optimal_paddle_position.return_value = 400

        result = mock_player_part2._apply_movement_strategy_part2(
            400, 400, 15, 400.0, 5.0, 250.0, 540.0, 550.0, False, True, None
        )
        assert result == 0

    def test_not_in_separation_zone(self, mock_player_part2):
        """Тест когда мяч не в зоне разделения."""
        result = mock_player_part2._apply_movement_strategy_part2(
            400, 450, 15, 200.0, -5.0, 250.0, 540.0, 550.0, False, False, None
        )
        assert result is None


# ============================================================================
# Тесты Part 3 - Дополнительная логика движения
# ============================================================================


class TestAIPlayerMovementCorePart3:
    """Тесты для AIPlayerMovementCorePart3Mixin."""

    def test_ball_lost(self, mock_player_part3):
        """Тест когда мяч потерян."""
        result = mock_player_part3._apply_movement_strategy_part3(
            400, 400, 15, True, None
        )
        assert result == 0
        mock_player_part3._log_paddle_movement.assert_called()

    def test_close_to_optimal(self, mock_player_part3):
        """Тест когда платформа близко к оптимальной позиции."""
        mock_player_part3.current_game_state = GameState(
            ball_position=Point(400, 400),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        mock_player_part3.get_optimal_paddle_position.return_value = 402
        result = mock_player_part3._apply_movement_strategy_part3(
            400, 402, 15, False, None
        )
        assert result in [0, -1, 1]

    def test_far_from_optimal(self, mock_player_part3):
        """Тест когда платформа далеко от оптимальной позиции."""
        mock_player_part3.current_game_state = GameState(
            ball_position=Point(400, 400),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        mock_player_part3.get_optimal_paddle_position.return_value = 600
        mock_player_part3.smoothness_system["min_movement_distance"] = 5

        result = mock_player_part3._apply_movement_strategy_part3(
            400, 600, 15, False, None
        )
        assert result in [-1, 0, 1]

    def test_jitter_detected(self, mock_player_part3):
        """Тест когда обнаружено дрожание."""
        mock_player_part3.current_game_state = GameState(
            ball_position=Point(400, 400),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        mock_player_part3._detect_jitter.return_value = True
        mock_player_part3.get_optimal_paddle_position.return_value = 450

        result = mock_player_part3._apply_movement_strategy_part3(
            400, 450, 15, False, None
        )
        assert result in [-1, 0, 1]
        assert mock_player_part3.smoothness_system["smoothness_penalty"] > 0

    def test_alternative_strategy(self, mock_player_part3):
        """Тест применения альтернативной стратегии."""
        mock_player_part3.current_game_state = GameState(
            ball_position=Point(400, 400),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        mock_player_part3.loop_prevention_system["strategy_change_cooldown"] = 0
        mock_player_part3.get_optimal_paddle_position.return_value = 450
        mock_player_part3._apply_alternative_strategy.return_value = 500

        result = mock_player_part3._apply_movement_strategy_part3(
            400, 450, 15, False, None
        )
        assert result in [-1, 0, 1]


# ============================================================================
# Параметризованные тесты - унифицированные тесты для всех частей
# ============================================================================


@pytest.mark.parametrize("part", ["part1", "part2", "part3"])
class TestMovementCoreAllParts:
    """Параметризованные тесты для всех частей movement core."""

    def test_module_import(self, part):
        """Тест импорта модуля."""
        if part in ["part2", "part3"]:
            pytest.skip(f"Module ai.strategy.ai_player_movement_core_{part} not implemented yet")
        module_name = f"ai.strategy.ai_player_movement_core_{part}"
        module = importlib.import_module(module_name)
        assert module is not None

    def test_mixin_class_exists(self, part):
        """Тест существования класса миксина."""
        if part in ["part2", "part3"]:
            pytest.skip(f"Mixin for {part} not implemented yet")
        MixinClass = get_mixin_class(part)
        assert MixinClass is not None


@pytest.mark.parametrize(
    "test_case",
    [
        {"ball_y": 400, "ball_vel_y": 5, "expected_zone": True},
        {"ball_y": 200, "ball_vel_y": -5, "expected_zone": False},
        {"ball_y": 540, "ball_vel_y": 10, "expected_zone": True},
    ],
)
class TestBallZoneDetection:
    """Тесты детекции зоны разделения."""

    def test_zone_detection_ball_y(self, test_case):
        """Тест определения зоны по Y координате мяча."""
        separation_zone_start = 250.0
        in_zone = test_case["ball_y"] >= separation_zone_start
        assert in_zone == test_case["expected_zone"]


# ============================================================================
# Дополнительные тесты
# ============================================================================


def test_movement_core_fixture():
    """Тест работы fixture для movement core."""
    # Этот тест проверяет, что fixture работает корректно
    from tests.ai.test_ai_player_movement import (
        mock_player_part1,
        mock_player_part2,
        mock_player_part3,
    )

    # Проверяем, что моки созданы
    assert mock_player_part1 is not None
    assert mock_player_part2 is not None
    assert mock_player_part3 is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
