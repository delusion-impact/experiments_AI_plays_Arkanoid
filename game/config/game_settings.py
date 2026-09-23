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

from ai.logging_config import get_log_level as _get_log_level


logger = logging.getLogger(__name__)
if logger.level == logging.NOTSET:
    try:
        logger.setLevel(_get_log_level())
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
