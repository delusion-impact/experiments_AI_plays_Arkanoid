"""
Настройки игры Арканоид - комбайнер модулей.

Содержит константы, валидаторы и менеджер настроек для игровых параметров.
Разбит на подмодули: constants, validator, io, manager.
"""

import logging
import sys

from .level_settings import LevelSettingsManager
from .settings_constants import SettingsConstants
from .settings_io import (
    FileSystemInterface,
    RealFileSystem,
    get_game_directory,
    get_settings_file_path,
    safe_join_path,
)
from .settings_manager import SettingsManager
from .settings_validator import SettingsValidator

logger = logging.getLogger(__name__)
if logger.level == logging.NOTSET:
    try:
        try:
            from ai.logging_config import (
                get_log_level,
            )
        except ImportError:
            import os

            ai_path = os.path.join(
                os.path.dirname(
                    os.path.dirname(os.path.dirname(__file__))
                ),
                "ai",
            )
            if ai_path not in sys.path:
                sys.path.insert(0, ai_path)
            from logging_config import (
                get_log_level,
            )
        logger.setLevel(get_log_level())
    except (ImportError, ModuleNotFoundError):
        logger.setLevel(logging.DEBUG)

__all__ = [
    "LevelSettingsManager",
    "SettingsConstants",
    "SettingsManager",
    "SettingsValidator",
    "FileSystemInterface",
    "RealFileSystem",
    "get_game_directory",
    "get_settings_file_path",
    "safe_join_path",
]
