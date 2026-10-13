"""
Тесты для модуля settings.py
"""

from game.settings import SettingsManager, SettingsValidator

from .conftest import create_minimal_settings


class TestSettingsValidator:
    """Тесты для SettingsValidator."""

    def test_validate_settings(self):
        """Тест валидации настроек."""
        settings = {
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
            "loop_detector_bounce_without_brick": True,
            "emergency_loop_exit_enabled": True,
            "ai_console_log_enabled": True,
        }
        validated = SettingsValidator.validate_settings(settings)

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

    def test_get_delete_ai_logs_on_start(self):
        """Тест получения настройки удаления логов."""
        manager = SettingsManager(lazy_load=True)
        should_delete = manager.get_delete_ai_logs_on_start()

        assert isinstance(should_delete, bool)

    def test_set_delete_ai_logs_on_start(self, tmp_path):
        """Тест установки настройки удаления логов."""
        settings_file = create_minimal_settings(tmp_path)
        manager = SettingsManager(settings_file=settings_file, lazy_load=True)

        manager.set_delete_ai_logs_on_start(False)
        should_delete = manager.get_delete_ai_logs_on_start()

        assert should_delete is False
