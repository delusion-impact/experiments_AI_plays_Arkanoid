"""Константы настроек игры Арканоид."""

from ..game_config import (
    BALL_SPEED_DEFAULT,
    BALL_SPEED_MAX,
    BALL_SPEED_MIN,
)


class SettingsConstants:
    """Константы для настроек игры Арканоид."""

    DEFAULT_BALL_SPEED: int = BALL_SPEED_DEFAULT
    MIN_BALL_SPEED: int = BALL_SPEED_MIN
    MAX_BALL_SPEED: int = BALL_SPEED_MAX

    FRAME_TIME_MS: float = 16.67
    TRAJECTORY_CALC_TIME_MS: float = 5.0
    SAFETY_MARGIN_MS: float = 5.0

    MAX_SETTINGS_FILE_SIZE: int = 1024 * 1024
    SETTINGS_VERSION: int = 1

    DEFAULT_DELETE_AI_LOGS_ON_START: bool = True
    DEFAULT_MUSIC_ON_START: bool = True

    DEFAULT_MAX_BLOCKS: int = 5
    MIN_MAX_BLOCKS: int = 1
    MAX_MAX_BLOCKS: int = 50

    @classmethod
    def get_max_ball_speed(cls) -> int:
        """Возвращает максимальную скорость мяча."""
        return cls.MAX_BALL_SPEED

    @classmethod
    def validate_ball_speed_range(cls, speed: int) -> bool:
        """Проверяет, что скорость мяча находится в допустимом диапазоне."""
        return cls.MIN_BALL_SPEED <= speed <= cls.MAX_BALL_SPEED
