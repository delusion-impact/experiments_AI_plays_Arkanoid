"""Интерфейс файловой системы и утилиты для работы с путями настроек."""

import json
import logging
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Protocol

logger = logging.getLogger(__name__)


class FileSystemInterface(Protocol):
    """Протокол для работы с файловой системой (для тестирования)."""

    def read_json(self, path: Path) -> Dict[str, Any]:
        ...

    def write_json(self, path: Path, data: Dict[str, Any]) -> None:
        ...

    def exists(self, path: Path) -> bool:
        ...

    def get_size(self, path: Path) -> int:
        ...

    def mkdir(
        self, path: Path, parents: bool = True, exist_ok: bool = True
    ) -> None:
        ...


class RealFileSystem:
    """Реальная реализация файловой системы."""

    def read_json(self, path: Path) -> Dict[str, Any]:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except OSError as e:
            logger.error(f"Ошибка чтения файла настроек {path}: {e}")
            raise
        except json.JSONDecodeError as e:
            logger.error(
                f"Некорректный JSON формат в файле настроек {path}: {e}"
            )
            raise

    def write_json(self, path: Path, data: Dict[str, Any]) -> None:
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError as e:
            logger.error(f"Ошибка записи в файл настроек {path}: {e}")
            raise

    def exists(self, path: Path) -> bool:
        return path.exists()

    def get_size(self, path: Path) -> int:
        return path.stat().st_size

    def mkdir(
        self, path: Path, parents: bool = True, exist_ok: bool = True
    ) -> None:
        path.mkdir(parents=parents, exist_ok=exist_ok)


def safe_join_path(base: str, *paths: str) -> str:
    """Безопасно объединяет пути с проверкой path traversal."""
    base_path = os.path.normpath(base)
    full_path = os.path.normpath(os.path.join(base, *paths))

    if os.name == "nt":
        base_path_win = os.path.normpath(base_path).replace("/", "\\")
        full_path_win = os.path.normpath(full_path).replace("/", "\\")
        if not full_path_win.startswith(base_path_win):
            raise ValueError(
                f"Путь выходит за пределы базовой директории: {full_path} "
                f"(базовая: {base_path})"
            )
    else:
        if not full_path.startswith(base_path):
            raise ValueError(
                f"Путь выходит за пределы базовой директории: {full_path} "
                f"(базовая: {base_path})"
            )

    return full_path


_settings_file_path_cache: Optional[str] = None


def get_game_directory() -> str:
    """Определяет каталог игры."""
    if not getattr(sys, "frozen", False):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        game_dir = os.path.dirname(current_dir)
        return game_dir
    return os.path.dirname(sys.executable)


def get_settings_file_path() -> str:
    """Возвращает полный путь к файлу настроек с кэшированием."""
    global _settings_file_path_cache

    if _settings_file_path_cache is not None:
        return _settings_file_path_cache

    try:
        game_dir = get_game_directory()

        if getattr(sys, "frozen", False):
            settings_path = os.path.join(game_dir, "settings.json")
            if not os.path.exists(settings_path):
                meipass_path = os.path.join(sys._MEIPASS, "settings.json")
                if os.path.exists(meipass_path):
                    try:
                        shutil.copy2(meipass_path, settings_path)
                        logger.info(
                            f"Файл настроек извлечен из exe: {settings_path}"
                        )
                    except (OSError, PermissionError) as e:
                        logger.warning(
                            f"Не удалось извлечь settings.json: {e}"
                        )
                        settings_path = meipass_path
        else:
            resources_dir = game_dir
            if not os.path.exists(resources_dir):
                try:
                    os.makedirs(resources_dir, exist_ok=True)
                except (OSError, PermissionError) as e:
                    logger.warning(
                        f"Не удалось создать каталог {resources_dir}: {e}"
                    )
                    current_dir = os.path.dirname(os.path.abspath(__file__))
                    src_dir = os.path.dirname(current_dir)
                    fallback_dir = os.path.join(src_dir, ".resources")
                    resources_dir = safe_join_path(fallback_dir, "")
                    if not os.path.exists(resources_dir):
                        try:
                            os.makedirs(resources_dir, exist_ok=True)
                        except (OSError, PermissionError) as e2:
                            logger.error(
                                f"Не удалось создать резервный каталог "
                                f"{resources_dir}: {e2}"
                            )
                            raise

            settings_path = os.path.join(resources_dir, "settings.json")

        _settings_file_path_cache = settings_path
        return settings_path

    except ValueError as e:
        logger.error(f"Обнаружен небезопасный путь: {e}")
        raise
