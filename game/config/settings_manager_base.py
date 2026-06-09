"""Базовый класс SettingsManager: инициализация и внешние переопределения."""

import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

from .level_settings import LevelSettingsManager
from .settings_constants import SettingsConstants
from .settings_io import FileSystemInterface, RealFileSystem, get_settings_file_path

logger = logging.getLogger(__name__)


class SettingsManagerBase:
    """Базовый класс менеджера настроек с инициализацией и overrides."""

    def __init__(
        self,
        settings_file: Optional[str] = None,
        lazy_load: bool = False,
        fs: Optional[FileSystemInterface] = None,
        cli_args: Optional[Dict[str, Any]] = None,
    ) -> None:
        self._settings_file = (
            Path(settings_file)
            if settings_file
            else Path(get_settings_file_path())
        )
        from .settings_validator import SettingsValidator
        self._validator = SettingsValidator()
        self._fs = fs if fs is not None else RealFileSystem()

        self._settings: Dict[str, Any] = {
            "version": SettingsConstants.SETTINGS_VERSION,
            "ball_speed": SettingsConstants.DEFAULT_BALL_SPEED,
            "delete_ai_logs_on_start": (
                SettingsConstants.DEFAULT_DELETE_AI_LOGS_ON_START
            ),
            "music_on_start": SettingsConstants.DEFAULT_MUSIC_ON_START,
            "ai_console_log_enabled": False,
        }

        self.level_settings = LevelSettingsManager()
        self._loaded = not lazy_load
        self._dirty = False

        if not lazy_load:
            self.load_settings()
            self._migrate_settings()
        self._cli_args = cli_args

    @property
    def settings(self) -> Dict[str, Any]:
        if not self._loaded:
            self.load_settings()
            self._migrate_settings()
            self._loaded = True
            self._apply_external_overrides(
                getattr(self, "_cli_args", None)
            )
        return self._settings

    def _apply_external_overrides(
        self, cli_args: Optional[Dict[str, Any]] = None
    ) -> None:
        overrides: Dict[str, Any] = {}

        env_map = {
            "GAME_BALL_SPEED": "ball_speed",
            "GAME_DELETE_AI_LOGS_ON_START": "delete_ai_logs_on_start",
            "GAME_MUSIC_ON_START": "music_on_start",
            "GAME_SETTINGS_VERSION": "version",
        }

        for env_name, key in env_map.items():
            val = os.getenv(env_name)
            if val is None:
                continue
            try:
                if key in ("ball_speed", "version"):
                    overrides[key] = int(val)
                else:
                    overrides[key] = val.lower() in ("1", "true", "yes", "on")
            except Exception:
                continue

        if cli_args:
            for k, v in cli_args.items():
                if k in (
                    "version",
                    "ball_speed",
                    "delete_ai_logs_on_start",
                    "music_on_start",
                ):
                    overrides[k] = v

        if not overrides:
            return

        self._settings.update(overrides)
        self._dirty = True
