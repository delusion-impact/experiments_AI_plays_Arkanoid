"""
Тесты для модуля settings.py
"""

import json

from game.settings import SettingsConstants, SettingsManager, SettingsValidator


def _create_minimal_settings(tmp_path):
    settings = {
        "version": 1,
        "ball_speed": 5,
        "delete_ai_logs_on_start": False,
        "music_on_start": False,
        "loop_detection_enabled": True,
        "loop_detector_big_swing": True,
        "loop_detector_movement_pattern": True,
        "loop_detector_small_oscillations": True,
        "loop_detector_corner_oscillator": True,
        "loop_detector_vertical_trajectories": True,
        "loop_detector_ceiling_bounces": True,
        "loop_detector_y_position_loop": True,
        "loop_detector_vertical_bounce_loop": True,
        "loop_detector_no_brick_hit_timeout": True,
        "loop_detector_paddle_oscillation": True,
        "emergency_loop_exit_enabled": True,
    }
    settings_file = tmp_path / "settings.json"
    with open(settings_file, "w") as f:
        json.dump(settings, f)
    return str(settings_file)


class TestSettingsConstants:
    """Тесты для SettingsConstants."""

    def test_default_ball_speed(self):
        """Тест скорости мяча по умолчанию."""
        assert SettingsConstants.DEFAULT_BALL_SPEED == 5
        assert SettingsConstants.MIN_BALL_SPEED == 1
        assert SettingsConstants.MAX_BALL_SPEED == 30

    def test_get_max_ball_speed(self):
        """Тест метода get_max_ball_speed."""
        assert SettingsConstants.get_max_ball_speed() == 30

    def test_validate_ball_speed_range(self):
        """Тест валидации диапазона скорости."""
        assert SettingsConstants.validate_ball_speed_range(5) is True
        assert SettingsConstants.validate_ball_speed_range(1) is True
        assert SettingsConstants.validate_ball_speed_range(30) is True
        assert SettingsConstants.validate_ball_speed_range(0) is False
        assert SettingsConstants.validate_ball_speed_range(31) is False


class TestSettingsValidator:
    """Тесты для SettingsValidator."""

    def test_validate_ball_speed_valid(self):
        """Тест валидации валидной скорости."""
        speed = SettingsValidator.validate_ball_speed(7)
        assert speed == 7

    def test_validate_ball_speed_invalid_type(self):
        """Тест валидации некорректного типа."""
        speed = SettingsValidator.validate_ball_speed("invalid")
        assert speed == SettingsConstants.DEFAULT_BALL_SPEED

    def test_validate_ball_speed_out_of_range(self):
        """Тест валидации скорости вне диапазона."""
        speed = SettingsValidator.validate_ball_speed(40)
        assert speed == SettingsConstants.DEFAULT_BALL_SPEED

    def test_validate_settings(self):
        """Тест валидации настроек."""
        settings = {
            "ball_speed": 6,
            "delete_ai_logs_on_start": True,
            "music_on_start": False,
            "version": 1,
            "loop_detection_enabled": True,
            "loop_detector_big_swing": True,
            "loop_detector_movement_pattern": True,
            "loop_detector_small_oscillations": True,
            "loop_detector_corner_oscillator": True,
            "loop_detector_vertical_trajectories": True,
            "loop_detector_ceiling_bounces": True,
            "loop_detector_y_position_loop": True,
            "loop_detector_vertical_bounce_loop": True,
            "loop_detector_no_brick_hit_timeout": True,
            "loop_detector_paddle_oscillation": True,
            "emergency_loop_exit_enabled": True,
        }
        validated = SettingsValidator.validate_settings(settings)

        assert validated["ball_speed"] == 6
        assert validated["delete_ai_logs_on_start"] is True
        assert validated["music_on_start"] is False
        assert validated["version"] == 1
        assert validated["loop_detection_enabled"] is True
        assert validated["emergency_loop_exit_enabled"] is True


class TestSettingsManager:
    """Тесты для класса SettingsManager."""

    def test_init_lazy_load(self):
        """Тест инициализации с lazy_load."""
        manager = SettingsManager(lazy_load=True)

        assert manager is not None

    def test_get_ball_speed(self):
        """Тест получения скорости мяча."""
        manager = SettingsManager(lazy_load=True)
        speed = manager.get_ball_speed()

        assert isinstance(speed, int)
        assert 1 <= speed <= 30

    def test_set_ball_speed(self, tmp_path):
        """Тест установки скорости мяча."""
        settings_file = _create_minimal_settings(tmp_path)
        manager = SettingsManager(settings_file=settings_file, lazy_load=True)

        manager.set_ball_speed(7)
        speed = manager.get_ball_speed()

        assert speed == 7

    def test_get_delete_ai_logs_on_start(self):
        """Тест получения настройки удаления логов."""
        manager = SettingsManager(lazy_load=True)
        should_delete = manager.get_delete_ai_logs_on_start()

        assert isinstance(should_delete, bool)

    def test_set_delete_ai_logs_on_start(self, tmp_path):
        """Тест установки настройки удаления логов."""
        settings_file = _create_minimal_settings(tmp_path)
        manager = SettingsManager(settings_file=settings_file, lazy_load=True)

        manager.set_delete_ai_logs_on_start(False)
        should_delete = manager.get_delete_ai_logs_on_start()

        assert should_delete is False
