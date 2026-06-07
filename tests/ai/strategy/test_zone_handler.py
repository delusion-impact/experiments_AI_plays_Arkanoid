"""
Тесты для модуля ai/strategy/zone_handler.py
"""

from unittest.mock import Mock

import pytest

from ai.config import AIConfig
from ai.game_state import GameState, Point
from ai.strategy.zone_handler import ZoneHandler


class TestZoneHandler:
    """Тесты для ZoneHandler."""

    @pytest.fixture
    def config(self):
        """Фикстура для конфигурации AI."""
        config = Mock()
        config.zones.ball_reset_height = 50.0
        return config

    @pytest.fixture
    def separation_zone_tracker(self):
        """Фикстура для трекера зоны разделения."""
        tracker = Mock()
        tracker.separation_zone_start = 250.0
        tracker.paddle_zone_start = 450.0
        tracker.target_position_set = False
        tracker.target_position = None
        tracker.ball_entered_separation_zone = False
        return tracker

    @pytest.fixture
    def reaction_time_tracker(self):
        """Фикстура для трекера времени реакции."""
        return Mock()

    @pytest.fixture
    def loop_prevention_system(self):
        """Фикстура для системы предотвращения зацикливания."""
        return {"loop_exit_cooldown": 0}

    @pytest.fixture
    def zone_handler(
        self,
        config,
        separation_zone_tracker,
        reaction_time_tracker,
        loop_prevention_system,
    ):
        """Фикстура для ZoneHandler."""
        return ZoneHandler(
            screen_width=800,
            screen_height=600,
            config=config,
            separation_zone_tracker=separation_zone_tracker,
            reaction_time_tracker=reaction_time_tracker,
            loop_prevention_system=loop_prevention_system,
        )

    def test_calculate_zones(self, zone_handler):
        """Тест расчета границ зон."""
        zones = zone_handler.calculate_zones()
        assert zones["separation_zone_start"] == 250.0
        assert zones["paddle_zone_start"] == 450.0

    def test_handle_bricks_zone_no_reset(self, zone_handler, config):
        """Тест обработки зоны кубиков без сброса."""
        game_state = GameState(
            ball_position=Point(400, 100),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        zone_handler.separation_zone_tracker.target_position_set = True

        result = zone_handler.handle_bricks_zone(100.0, game_state)

        assert result == 0
        # Поскольку target_position_set=True, сброс не должен происходить
        assert (
            zone_handler.separation_zone_tracker.ball_entered_separation_zone
            is False
        )

    def test_handle_bricks_zone_with_reset(self, zone_handler, config):
        """Тест обработки зоны кубиков со сбросом."""
        game_state = GameState(
            ball_position=Point(400, 30),  # Ниже ball_reset_height
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        zone_handler.separation_zone_tracker.target_position_set = False

        result = zone_handler.handle_bricks_zone(30.0, game_state)

        assert result == 0
        assert (
            zone_handler.separation_zone_tracker.ball_entered_separation_zone
            is False
        )

    def test_handle_separation_zone_ball_moving_down_first_entry(
        self, zone_handler
    ):
        """Тест зоны разделения: мяч движется вниз, первое вход."""
        zones = zone_handler.calculate_zones()
        game_state = GameState(
            ball_position=Point(400, 300),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )

        result = zone_handler.handle_separation_zone(
            300.0, 5.0, zones, game_state
        )

        assert result is None  # Продолжаем расчет
        assert (
            zone_handler.separation_zone_tracker.ball_entered_separation_zone
            is True
        )
        zone_handler.reaction_time_tracker.on_ball_enter_separation_zone.assert_called_once()

    def test_handle_separation_zone_ball_moving_down_target_set(
        self, zone_handler
    ):
        """Тест зоны разделения: мяч движется вниз, цель установлена."""
        zones = zone_handler.calculate_zones()
        zone_handler.separation_zone_tracker.target_position_set = True
        game_state = GameState(
            ball_position=Point(400, 300),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )

        result = zone_handler.handle_separation_zone(
            300.0, 5.0, zones, game_state
        )

        assert result is None  # Обрабатывается через _handle_fixed_target

    def test_handle_separation_zone_ball_moving_up_no_cooldown(
        self, zone_handler
    ):
        """Тест зоны разделения: мяч движется вверх, без cooldown."""
        zones = zone_handler.calculate_zones()
        zone_handler.separation_zone_tracker.target_position_set = True
        game_state = GameState(
            ball_position=Point(400, 300),
            ball_velocity=Point(5, -5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )

        result = zone_handler.handle_separation_zone(
            300.0, -5.0, zones, game_state
        )

        assert result == 0  # Не двигаемся
        # Мяч движется вверх — цель НЕ сбрасывается, она сохраняется для следующего цикла
        assert (
            zone_handler.separation_zone_tracker.target_position_set is True
        )  # Сохраняется

    def test_handle_separation_zone_ball_moving_up_with_cooldown(
        self, zone_handler
    ):
        """Тест зоны разделения: мяч движется вверх, с активным cooldown."""
        zones = zone_handler.calculate_zones()
        zone_handler.separation_zone_tracker.target_position_set = True
        zone_handler.loop_prevention_system["loop_exit_cooldown"] = (
            5  # Активен
        )
        game_state = GameState(
            ball_position=Point(400, 300),
            ball_velocity=Point(5, -5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )

        result = zone_handler.handle_separation_zone(
            300.0, -5.0, zones, game_state
        )

        assert result == 0  # Не двигаемся
        assert (
            zone_handler.separation_zone_tracker.target_position_set is True
        )  # НЕ сброс

    def test_handle_separation_zone_ball_outside_zone(self, zone_handler):
        """Тест зоны разделения: мяч вне зоны."""
        zones = zone_handler.calculate_zones()
        game_state = GameState(
            ball_position=Point(400, 500),  # Ниже paddle_zone_start
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )

        result = zone_handler.handle_separation_zone(
            500.0, 5.0, zones, game_state
        )

        assert result is None

    def test_handle_upward_movement_ball_above_reset_height(
        self, zone_handler
    ):
        """Тест движения вверх: мяч выше reset height."""
        game_state = GameState(
            ball_position=Point(500, 100),
            ball_velocity=Point(5, -5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )

        result = zone_handler.handle_upward_movement(100.0, game_state, 400)

        assert result == 1  # Двигаемся вправо к мячу

    def test_handle_upward_movement_ball_at_ceiling(self, zone_handler):
        """Тест движения вверх: мяч у потолка."""
        game_state = GameState(
            ball_position=Point(400, 40),  # Ниже reset height
            ball_velocity=Point(5, -5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )

        result = zone_handler.handle_upward_movement(40.0, game_state, 400)

        assert result == 0  # Не двигаемся
