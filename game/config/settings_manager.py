"""SettingsManager — главный менеджер настроек игры."""

from typing import Any, Dict

from .settings_constants import SettingsConstants
from .settings_manager_base import SettingsManagerBase
from .settings_manager_io import SettingsManagerIO


class SettingsManager(SettingsManagerBase, SettingsManagerIO):
    """Менеджер настроек игры с валидацией, версионированием и lazy load."""

    def get_ball_speed(self) -> int:
        speed = self._settings.get(
            "ball_speed", SettingsConstants.DEFAULT_BALL_SPEED
        )
        return self._validator.validate_ball_speed(speed)

    def set_ball_speed(self, speed: int) -> None:
        if not self._loaded:
            self.load_settings()

        if not SettingsConstants.validate_ball_speed_range(speed):
            raise ValueError(
                f"Скорость мяча должна быть от 1 до "
                f"{SettingsConstants.get_max_ball_speed()}, "
                f"получено {speed}"
            )

        self._settings["ball_speed"] = speed
        self._dirty = True
        self.save_settings()

    def get_max_blocks(self) -> int:
        if not self._loaded:
            self.load_settings()
        val = self._settings.get(
            "max_blocks", SettingsConstants.DEFAULT_MAX_BLOCKS
        )
        from .settings_validator import SettingsValidator
        return SettingsValidator.validate_max_blocks(val)

    def set_max_blocks(self, value: int) -> None:
        if not self._loaded:
            self.load_settings()
        if (
            not isinstance(value, int)
            or value < SettingsConstants.MIN_MAX_BLOCKS
            or value > SettingsConstants.MAX_MAX_BLOCKS
        ):
            raise ValueError(
                f"max_blocks должно быть от "
                f"{SettingsConstants.MIN_MAX_BLOCKS} до "
                f"{SettingsConstants.MAX_MAX_BLOCKS}, получено {value}"
            )
        self._settings["max_blocks"] = value
        self._dirty = True
        self.save_settings()

    def get_delete_ai_logs_on_start(self) -> bool:
        return bool(
            self._settings.get(
                "delete_ai_logs_on_start",
                SettingsConstants.DEFAULT_DELETE_AI_LOGS_ON_START,
            )
        )

    def set_delete_ai_logs_on_start(self, value: bool) -> None:
        if not self._loaded:
            self.load_settings()
        self._settings["delete_ai_logs_on_start"] = bool(value)
        self._dirty = True
        self.save_settings()

    def get_music_on_start(self) -> bool:
        return bool(
            self._settings.get(
                "music_on_start",
                SettingsConstants.DEFAULT_MUSIC_ON_START,
            )
        )

    def get_loop_detection_enabled(self) -> bool:
        return bool(self._settings["loop_detection_enabled"])

    def get_loop_detector_big_swing(self) -> bool:
        return bool(self._settings["loop_detector_big_swing"])

    def get_loop_detector_movement_pattern(self) -> bool:
        return bool(self._settings["loop_detector_movement_pattern"])

    def get_loop_detector_small_oscillations(self) -> bool:
        return bool(self._settings["loop_detector_small_oscillations"])

    def get_loop_detector_corner_oscillator(self) -> bool:
        return bool(self._settings["loop_detector_corner_oscillator"])

    def get_loop_detector_vertical_trajectories(self) -> bool:
        return bool(self._settings["loop_detector_vertical_trajectories"])

    def get_loop_detector_ceiling_bounces(self) -> bool:
        return bool(self._settings["loop_detector_ceiling_bounces"])

    def get_loop_detector_y_position_loop(self) -> bool:
        return bool(self._settings["loop_detector_y_position_loop"])

    def get_loop_detector_vertical_bounce_loop(self) -> bool:
        return bool(self._settings["loop_detector_vertical_bounce_loop"])

    def get_loop_detector_no_brick_hit_timeout(self) -> bool:
        return bool(self._settings["loop_detector_no_brick_hit_timeout"])

    def get_emergency_loop_exit_enabled(self) -> bool:
        return bool(self._settings["emergency_loop_exit_enabled"])

    def get_ai_console_log_enabled(self) -> bool:
        return bool(self.settings.get("ai_console_log_enabled", False))
