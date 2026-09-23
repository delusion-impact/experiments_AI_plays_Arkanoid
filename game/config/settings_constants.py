"""Константы настроек игры Арканоид."""


class SettingsConstants:
    """Константы для настроек игры Арканоид."""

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
