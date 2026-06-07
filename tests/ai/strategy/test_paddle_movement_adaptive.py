"""
Тесты для PaddleMovementAdaptiveMixin
Модуль: ai/strategy/paddle_movement_adaptive.py
Приоритет: 🔴 ОЧЕНЬ ВЫСОКИЙ
Текущее покрытие: 1.33%
"""

from dataclasses import dataclass
from typing import Dict, Optional
from unittest.mock import Mock, patch

import pytest

from ai.strategy.paddle_movement_adaptive import (
    PaddleMovementAdaptiveMixin,
)
from ai.strategy.zone_handler import ZoneHandler
from tests.ai.conftest import MockPosition


@dataclass
class MockGameState:
    ball_position: MockPosition
    ball_velocity: MockPosition
    paddle_position: MockPosition


class TestablePaddleMovementAdaptive(PaddleMovementAdaptiveMixin):
    """Тестовая реализация миксина с минимальными зависимостями"""

    def __init__(self):
        self.current_game_state: Optional[MockGameState] = None
        self.target_tracker = Mock()
        self.separation_zone_tracker = Mock()
        self.trajectory_predictor = Mock()
        self.config = Mock()
        self._logger = Mock()
        self._last_ball_position: Optional[MockPosition] = None
        self._last_ball_velocity: Optional[MockPosition] = None
        self.screen_width = 800
        self.screen_height = 600
        self.loop_prevention_system = {"emergency_loop_exit": False}

    def get_optimal_paddle_position(self) -> Optional[int]:
        return 400

    def _fallback_movement(self, current_x: int, paddle_speed: int) -> int:
        return 0

    def _get_adaptive_early_zone_start(
        self, ball_speed: float, separation_zone_start: float
    ) -> float:
        return separation_zone_start - (ball_speed * 10)

    def _get_adaptive_tolerance(
        self,
        ball_vel_y: float,
        distance: float,
        paddle_speed: int,
        is_critical: bool,
    ) -> int:
        base_tolerance = paddle_speed // 2
        if is_critical:
            return max(2, base_tolerance // 2)
        return base_tolerance

    def _clamp_paddle_position(self, x: int) -> int:
        return max(60, min(740, x))

    def _validate_movement(self, movement: int) -> int:
        return movement

    def _detect_brick_bounce(self) -> bool:
        return False

    def _predict_exact_landing_position(self) -> float:
        return 400.0

    def _update_loop_tracking(
        self, movement: int, current_x: int, target_pos: int
    ) -> None:
        pass

    def _update_smoothness_tracking(
        self, movement: int, current_x: float
    ) -> None:
        pass

    def _log_paddle_movement(
        self,
        current_x: float,
        target_pos: float,
        source: str,
        confidence: float,
    ) -> None:
        pass


class TestPaddleMovementAdaptive:
    """Тесты для адаптивного движения платформы"""

    @pytest.fixture
    def strategy(self) -> TestablePaddleMovementAdaptive:
        obj = TestablePaddleMovementAdaptive()
        obj.target_tracker.is_target_set.return_value = False
        obj.target_tracker.get_target_position.return_value = None
        obj.separation_zone_tracker.last_ball_vel_y = None
        # Явно настраиваем config для ball_radius (Mock не даёт int по умолчанию)
        from unittest.mock import PropertyMock

        obj.config.ball = Mock()
        type(obj.config.ball).radius = PropertyMock(return_value=8)
        # Мок для trajectory_predictor: predict_paddle_intersection возвращает None,
        # чтобы код шёл в _predict_exact_landing_position()
        obj.trajectory_predictor.predict_paddle_intersection.return_value = (
            None
        )
        return obj

    @pytest.fixture
    def zones(self) -> Dict[str, float]:
        return {"separation_zone_start": 250.0, "paddle_zone_start": 450.0}

    # -------------------------------------------------------------------------
    # Тесты для метода _set_new_target
    # -------------------------------------------------------------------------

    def test_set_new_target_outside_target_zone(self, strategy, zones):
        """Тест: мяч вне целевой зоны - возвращается None"""
        result = strategy._set_new_target(
            current_x=400,
            paddle_speed=6,
            ball_y=100.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result is None
        strategy.target_tracker.set_target_position.assert_not_called()

    def test_set_new_target_ball_moving_upward(self, strategy, zones):
        """Тест: мяч летит вверх - возвращается None"""
        result = strategy._set_new_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=-5.0,
            zones=zones,
        )

        assert result is None

    def test_set_new_target_ball_below_paddle(self, strategy, zones):
        """Тест: мяч уже ниже платформы - возвращается None"""
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(400, 550),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
        )

        result = strategy._set_new_target(
            current_x=400,
            paddle_speed=6,
            ball_y=550.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result is None

    def test_set_new_target_sets_new_position(self, strategy, zones):
        """Тест: установка новой целевой позиции при валидных условиях"""
        strategy.target_tracker.is_target_set.return_value = False
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
        )

        result = strategy._set_new_target(
            current_x=380,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result is not None
        strategy.target_tracker.set_target_position.assert_called_once()

    def test_set_new_target_movement_direction_right(self, strategy, zones):
        """Тест: корректное направление движения вправо"""
        strategy.target_tracker.is_target_set.return_value = False
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(500, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
        )

        result = strategy._set_new_target(
            current_x=380,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result == 1

    def test_set_new_target_movement_direction_left(self, strategy, zones):
        """Тест: корректное направление движения влево"""
        strategy.target_tracker.is_target_set.return_value = False
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(300, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
        )

        result = strategy._set_new_target(
            current_x=420,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result == -1

    # -------------------------------------------------------------------------
    # Тесты для метода _handle_fixed_target
    # -------------------------------------------------------------------------

    def test_handle_fixed_target_no_target_set(self, strategy, zones):
        """Тест: цель не установлена - возвращается None"""
        strategy.target_tracker.is_target_set.return_value = False

        result = strategy._handle_fixed_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result is None

    def test_handle_fixed_target_ball_lost(self, strategy, zones):
        """Тест: мяч потерян - возвращается None"""
        strategy.target_tracker.is_target_set.return_value = True
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(400, 550),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
        )

        result = strategy._handle_fixed_target(
            current_x=400,
            paddle_speed=6,
            ball_y=550.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result is None

    def test_handle_fixed_target_movement_right(self, strategy, zones):
        """Тест: live recalculation — движение к точке пересечения справа"""
        strategy.target_tracker.is_target_set.return_value = True
        strategy.target_tracker.get_target_position.return_value = 600
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(
                5, 5
            ),  # vel_x=5 → landing=400+5*40=600 → right
            paddle_position=MockPosition(400, 500),
        )
        strategy._last_ball_position = None
        strategy._last_ball_velocity = None
        strategy.target_tracker.check_wall_bounce.return_value = False
        strategy.separation_zone_tracker.last_ball_vel_y = 5.0
        strategy.loop_prevention_system = {"emergency_loop_exit": False}
        strategy.trajectory_predictor.predict_paddle_intersection.return_value = (
            None
        )
        strategy._predict_exact_landing_position = Mock(return_value=600.0)

        result = strategy._handle_fixed_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result == 1

    def test_handle_fixed_target_movement_left(self, strategy, zones):
        """Тест: live recalculation — движение к точке пересечения слева"""
        strategy.target_tracker.is_target_set.return_value = True
        strategy.target_tracker.get_target_position.return_value = 200
        strategy.target_tracker.get_target_source.return_value = "new_target"
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(
                -5, 5
            ),  # vel_x=-5 → landing=400-5*40=200 → left
            paddle_position=MockPosition(400, 500),
        )
        strategy._last_ball_position = None
        strategy._last_ball_velocity = None
        strategy.target_tracker.check_wall_bounce.return_value = False
        strategy.separation_zone_tracker.last_ball_vel_y = 5.0
        strategy.loop_prevention_system = {"emergency_loop_exit": False}
        strategy.trajectory_predictor.predict_paddle_intersection.return_value = (
            None
        )
        strategy._predict_exact_landing_position = Mock(return_value=200.0)

        result = strategy._handle_fixed_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result == -1

    def test_handle_fixed_target_at_position(self, strategy, zones):
        """Тест: платформа уже на целевой позиции"""
        strategy.target_tracker.is_target_set.return_value = True
        strategy.target_tracker.get_target_position.return_value = 400
        strategy.trajectory_predictor.predict_paddle_intersection.return_value = MockPosition(
            400, 500
        )
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
        )
        # Дополнительные моки
        strategy._last_ball_position = None
        strategy._last_ball_velocity = None
        strategy.target_tracker.check_wall_bounce.return_value = False
        strategy.separation_zone_tracker.last_ball_vel_y = 5.0
        strategy.loop_prevention_system = {"emergency_loop_exit": False}
        strategy.target_tracker.get_saved_velocity.return_value = 0

        result = strategy._handle_fixed_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result == 0

    def test_handle_fixed_target_edge_hit_moves_right(self, strategy, zones):
        """Тест: edge_hit_target обрабатывается первым — движение вправо."""
        strategy.loop_prevention_system = {"edge_hit_target": 600}
        strategy.target_tracker.is_target_set.return_value = True

        result = strategy._handle_fixed_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result == 1

    def test_handle_fixed_target_edge_hit_moves_left(self, strategy, zones):
        """Тест: edge_hit_target — движение влево."""
        strategy.loop_prevention_system = {"edge_hit_target": 200}
        strategy.target_tracker.is_target_set.return_value = True

        result = strategy._handle_fixed_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result == -1

    def test_handle_fixed_target_edge_hit_aligned(self, strategy, zones):
        """Тест: edge_hit_target достигнут — возвращаем 0."""
        strategy.loop_prevention_system = {"edge_hit_target": 400}
        strategy.target_tracker.is_target_set.return_value = True

        result = strategy._handle_fixed_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result == 0

    def test_set_new_target_emergency_hold_timer_not_modified(
        self, strategy, zones
    ):
        """Тест: emergency_hold_timer не изменяется при вызове _set_new_target."""
        strategy.loop_prevention_system = {
            "emergency_hold_timer": 5,
            "emergency_loop_exit": False,
        }
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(500, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
        )

        strategy._set_new_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert strategy.loop_prevention_system["emergency_hold_timer"] == 5

    def test_set_new_target_emergency_hold_follows_ball(self, strategy, zones):
        """Тест: при emergency_hold paddle следует за мячом."""
        strategy.loop_prevention_system = {
            "emergency_hold_timer": 5,
            "emergency_loop_exit": False,
        }
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(600, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
        )

        strategy._predict_exact_landing_position = lambda: 600.0
        result = strategy._set_new_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result == 1

    def test_set_new_target_emergency_hold_already_there(
        self, strategy, zones
    ):
        """Тест: paddle уже у мяча при emergency_hold — возвращаем 0."""
        strategy.loop_prevention_system = {
            "emergency_hold_timer": 5,
            "emergency_loop_exit": False,
        }
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(400, 300),
            ball_velocity=MockPosition(0, 5),
            paddle_position=MockPosition(400, 500),
        )

        result = strategy._set_new_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result == 0

    def test_set_new_target_emergency_hold_no_game_state(
        self, strategy, zones
    ):
        """Тест: emergency_hold без game_state — метод не падает."""
        strategy.loop_prevention_system = {
            "emergency_hold_timer": 5,
            "emergency_loop_exit": False,
        }
        strategy.current_game_state = None

        result = strategy._set_new_target(
            current_x=400,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        assert result is None

    def test_handle_fixed_target_target_frozen_time_to_paddle_under_5(
        self, strategy, zones
    ):
        """Тест: при time_to_paddle < 5 цель заморожена — вызовы сброса блокируются."""
        strategy.target_tracker.is_target_set.return_value = True
        strategy.target_tracker.get_target_position.return_value = 600
        strategy.target_tracker.get_target_source.return_value = (
            "final_zone_live_recalc"
        )
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(400, 580),
            ball_velocity=MockPosition(5, 5),
            paddle_position=MockPosition(600, 600),
        )
        strategy._last_ball_position = MockPosition(400, 570)
        strategy._last_ball_velocity = MockPosition(6, 5)
        strategy.target_tracker.check_wall_bounce.return_value = True
        strategy.separation_zone_tracker.last_ball_vel_y = 5.0
        strategy.loop_prevention_system = {"emergency_loop_exit": False}
        strategy.trajectory_predictor.predict_paddle_intersection.return_value = MockPosition(
            600, 600
        )
        strategy._predict_exact_landing_position = Mock(return_value=600.0)
        strategy.target_tracker.get_saved_velocity.return_value = 5.0

        result = strategy._handle_fixed_target(
            current_x=600,
            paddle_speed=6,
            ball_y=580.0,
            ball_vel_y=5.0,
            zones=zones,
        )

        # ball at y=580, paddle at y=600, distance=20, vel_y=5 → time_to_paddle=4
        # target_frozen = True → wall_bounce and other resets are blocked
        assert result is not None
        strategy.target_tracker.reset_target_position.assert_not_called()

    def test_handle_fixed_target_overshoot_no_buffer_zone(
        self, strategy, zones
    ):
        """Regression test: platform MUST move toward target when distance > tolerance.
        Old bug (КР1): paddle at 724, target 694, distance=30, tolerance=0 → stopped (buffer zone).
        Fixed: always move when dist > tolerance regardless of buffer zone."""
        strategy.target_tracker.is_target_set.return_value = True
        strategy.target_tracker.get_target_position.return_value = 694
        strategy.target_tracker.get_target_source.return_value = (
            "final_zone_live_recalc"
        )
        strategy.trajectory_predictor.predict_paddle_intersection.return_value = MockPosition(
            694, 500
        )
        strategy.current_game_state = MockGameState(
            ball_position=MockPosition(655, 300),
            ball_velocity=MockPosition(21, 23),
            paddle_position=MockPosition(724, 500),
        )
        strategy._last_ball_position = MockPosition(630, 277)
        strategy._last_ball_velocity = MockPosition(21, 23)
        strategy.target_tracker.check_wall_bounce.return_value = False
        strategy.separation_zone_tracker.last_ball_vel_y = 23.0
        strategy.loop_prevention_system = {"emergency_loop_exit": False}

        result = strategy._handle_fixed_target(
            current_x=724,
            paddle_speed=6,
            ball_y=300.0,
            ball_vel_y=23.0,
            zones=zones,
        )

        # Must move LEFT toward target 694, NOT return 0
        assert result == -1, f"Expected -1 (move left to target), got {result}"
