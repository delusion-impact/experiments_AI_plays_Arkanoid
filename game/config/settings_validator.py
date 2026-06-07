"""Валидатор настроек игры."""

import logging
from typing import Any, Dict

from .settings_constants import SettingsConstants

logger = logging.getLogger(__name__)


class SettingsValidator:
    """Валидатор настроек игры."""

    LOOP_REQUIRED_KEYS = [
        "loop_detection_enabled",
        "loop_detector_big_swing",
        "loop_detector_movement_pattern",
        "loop_detector_small_oscillations",
        "loop_detector_corner_oscillator",
        "loop_detector_vertical_trajectories",
        "loop_detector_ceiling_bounces",
        "loop_detector_y_position_loop",
        "loop_detector_vertical_bounce_loop",
        "loop_detector_no_brick_hit_timeout",
        "loop_detector_paddle_oscillation",
        "emergency_loop_exit_enabled",
    ]

    @staticmethod
    def validate_ball_speed(speed: Any) -> int:
        if not isinstance(speed, (int, float)):
            logger.warning(
                f"Некорректный тип скорости: {type(speed)}, "
                f"используется значение по умолчанию"
            )
            return SettingsConstants.DEFAULT_BALL_SPEED

        speed_int = int(speed)
        if not (
            SettingsConstants.MIN_BALL_SPEED <= speed_int <= SettingsConstants.MAX_BALL_SPEED
        ):
            logger.warning(
                f"Скорость {speed_int} вне допустимого диапазона "
                f"[{SettingsConstants.MIN_BALL_SPEED}, {SettingsConstants.MAX_BALL_SPEED}], "
                f"используется значение по умолчанию"
            )
            return SettingsConstants.DEFAULT_BALL_SPEED

        return speed_int

    @staticmethod
    def validate_max_blocks(value: Any) -> int:
        if not isinstance(value, (int, float)):
            logger.warning(
                f"Некорректный тип max_blocks: {type(value)}, "
                f"используется значение по умолчанию"
            )
            return SettingsConstants.DEFAULT_MAX_BLOCKS
        val = int(value)
        if val < SettingsConstants.MIN_MAX_BLOCKS:
            logger.warning(
                f"max_blocks={val} меньше минимума "
                f"{SettingsConstants.MIN_MAX_BLOCKS}, "
                f"используется {SettingsConstants.MIN_MAX_BLOCKS}"
            )
            return SettingsConstants.MIN_MAX_BLOCKS
        if val > SettingsConstants.MAX_MAX_BLOCKS:
            logger.warning(
                f"max_blocks={val} больше максимума "
                f"{SettingsConstants.MAX_MAX_BLOCKS}, "
                f"используется {SettingsConstants.MAX_MAX_BLOCKS}"
            )
            return SettingsConstants.MAX_MAX_BLOCKS
        return val

    @staticmethod
    def validate_settings(settings: Dict[str, Any]) -> Dict[str, Any]:
        missing = [k for k in SettingsValidator.LOOP_REQUIRED_KEYS if k not in settings]
        if missing:
            raise ValueError(
                f"В файле настроек отсутствуют обязательные ключи: {missing}. "
                f"Все loop-детекторы должны быть явно указаны в settings.json."
            )

        validated: Dict[str, Any] = {
            "version": int(settings["version"]),
            "ball_speed": SettingsValidator.validate_ball_speed(
                settings["ball_speed"]
            ),
            "delete_ai_logs_on_start": bool(
                settings["delete_ai_logs_on_start"]
            ),
            "music_on_start": bool(settings["music_on_start"]),
            "max_blocks": SettingsValidator.validate_max_blocks(
                settings.get("max_blocks", 5)
            ),
            "ai_console_log_enabled": bool(
                settings.get("ai_console_log_enabled", False)
            ),
        }
        for key in SettingsValidator.LOOP_REQUIRED_KEYS:
            validated[key] = bool(settings[key])

        return validated
