"""
Настройки уровней для игры Арканоид.
Содержит константы и менеджер для настроек уровней.

Позволяет управлять параметрами уровней, такими как:
- Сложность уровня
- Количество кирпичей
- Паттерны расположения кирпичей
- Прогрессия сложности
"""

import json
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, Protocol

# Настройка логирования
logger = logging.getLogger(__name__)
if logger.level == logging.NOTSET:
    try:
        try:
            from ai.logging_config import (
                get_log_level,  # type: ignore[import-untyped]
            )
        except ImportError:
            ai_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                "ai",
            )
            if ai_path not in sys.path:
                sys.path.insert(0, ai_path)
            from logging_config import (
                get_log_level,  # type: ignore[import-untyped]
            )
        logger.setLevel(get_log_level())
    except (ImportError, ModuleNotFoundError):
        logger.setLevel(logging.DEBUG)


# ============================================================================
# Константы уровней
# ============================================================================


class LevelSettingsConstants:
    """
    Константы для настроек уровней игры Арканоид.

    Содержит все константы, связанные с генерацией и параметрами уровней.
    """

    # Версия формата настроек уровней
    LEVEL_SETTINGS_VERSION: int = 1

    # Параметры сложности
    DEFAULT_LEVEL_DIFFICULTY: int = 1  # Уровень сложности по умолчанию
    MIN_LEVEL_DIFFICULTY: int = 1  # Минимальная сложность
    MAX_LEVEL_DIFFICULTY: int = 10  # Максимальная сложность

    # Параметры кирпичей
    DEFAULT_BRICK_COUNT: int = 30  # Количество кирпичей по умолчанию
    MIN_BRICK_COUNT: int = 10  # Минимальное количество кирпичей
    MAX_BRICK_COUNT: int = 50  # Максимальное количество кирпичей

    # Параметры генерации уровней
    DEFAULT_MIN_DISTANCE_TO_PADDLE: int = (
        325  # Минимальное расстояние до платформы
    )
    DEFAULT_LEVEL_SEED: int = 0  # Seed для генерации (0 = случайно)

    # Настройки сохранения/загрузки уровней
    MAX_LEVEL_FILE_SIZE: int = 1024 * 1024  # 1 MB

    @classmethod
    def get_max_difficulty(cls) -> int:
        """Возвращает максимальный уровень сложности."""
        return cls.MAX_LEVEL_DIFFICULTY

    @classmethod
    def validate_difficulty(cls, difficulty: int) -> bool:
        """Проверяет, что сложность в допустимом диапазоне."""
        return (
            cls.MIN_LEVEL_DIFFICULTY <= difficulty <= cls.MAX_LEVEL_DIFFICULTY
        )


# ============================================================================
# Валидатор настроек уровней
# ============================================================================


class LevelSettingsValidator:
    """Валидатор настроек уровней"""

    @staticmethod
    def validate_difficulty(difficulty: Any) -> int:
        """Валидирует уровень сложности."""
        if not isinstance(difficulty, (int, float)):
            logger.warning(
                f"Некорректный тип сложности: {type(difficulty)}, "
                f"используется значение по умолчанию"
            )
            return LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY

        difficulty_int = int(difficulty)

        if not LevelSettingsConstants.validate_difficulty(difficulty_int):
            logger.warning(
                f"Сложность {difficulty_int} вне допустимого диапазона "
                f"[{LevelSettingsConstants.MIN_LEVEL_DIFFICULTY}, "
                f"{LevelSettingsConstants.MAX_LEVEL_DIFFICULTY}], "
                f"используется значение по умолчанию"
            )
            return LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY

        return difficulty_int

    @staticmethod
    def validate_brick_count(count: Any) -> int:
        """Валидирует количество кирпичей."""
        if not isinstance(count, (int, float)):
            logger.warning(
                f"Некорректный тип количества кирпичей: {type(count)}, "
                f"используется значение по умолчанию"
            )
            return LevelSettingsConstants.DEFAULT_BRICK_COUNT

        count_int = int(count)

        if not (
            LevelSettingsConstants.MIN_BRICK_COUNT
            <= count_int
            <= LevelSettingsConstants.MAX_BRICK_COUNT
        ):
            logger.warning(
                f"Количество кирпичей {count_int} вне допустимого диапазона "
                f"[{LevelSettingsConstants.MIN_BRICK_COUNT}, "
                f"{LevelSettingsConstants.MAX_BRICK_COUNT}], "
                f"используется значение по умолчанию"
            )
            return LevelSettingsConstants.DEFAULT_BRICK_COUNT

        return count_int

    @staticmethod
    def validate_level_settings(settings: Dict[str, Any]) -> Dict[str, Any]:
        """Валидирует все настройки уровня."""
        validated: Dict[str, Any] = {
            "version": int(
                settings.get(
                    "version", LevelSettingsConstants.LEVEL_SETTINGS_VERSION
                )
            ),
            "difficulty": LevelSettingsValidator.validate_difficulty(
                settings.get(
                    "difficulty",
                    LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY,
                )
            ),
            "brick_count": LevelSettingsValidator.validate_brick_count(
                settings.get(
                    "brick_count", LevelSettingsConstants.DEFAULT_BRICK_COUNT
                )
            ),
            "min_distance_to_paddle": int(
                settings.get(
                    "min_distance_to_paddle",
                    LevelSettingsConstants.DEFAULT_MIN_DISTANCE_TO_PADDLE,
                )
            ),
            "level_seed": int(
                settings.get(
                    "level_seed", LevelSettingsConstants.DEFAULT_LEVEL_SEED
                )
            ),
        }

        return validated


# ============================================================================
# Интерфейс для работы с файловой системой (для тестирования)
# ============================================================================


class LevelFileSystemInterface(Protocol):
    """Протокол для работы с файловой системой (для тестирования)"""

    def read_json(self, path: Path) -> Dict[str, Any]:
        """Читает JSON из файла"""
        ...

    def write_json(self, path: Path, data: Dict[str, Any]) -> None:
        """Записывает JSON в файл"""
        ...

    def exists(self, path: Path) -> bool:
        """Проверяет существование файла/директории"""
        ...

    def get_size(self, path: Path) -> int:
        """Возвращает размер файла"""
        ...

    def mkdir(
        self, path: Path, parents: bool = True, exist_ok: bool = True
    ) -> None:
        """Создает директорию"""
        ...


class LevelRealFileSystem:
    """Реальная реализация файловой системы для уровней"""

    def read_json(self, path: Path) -> Dict[str, Any]:
        """Читает JSON из файла"""
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except OSError as e:
            logger.error(f"Ошибка чтения файла {path}: {e}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Некорректный JSON формат в файле {path}: {e}")
            raise

    def write_json(self, path: Path, data: Dict[str, Any]) -> None:
        """Записывает JSON в файл"""
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError as e:
            logger.error(f"Ошибка записи в файл {path}: {e}")
            raise

    def exists(self, path: Path) -> bool:
        """Проверяет существование файла/директории"""
        return path.exists()

    def get_size(self, path: Path) -> int:
        """Возвращает размер файла"""
        return path.stat().st_size

    def mkdir(
        self, path: Path, parents: bool = True, exist_ok: bool = True
    ) -> None:
        """Создает директорию"""
        path.mkdir(parents=parents, exist_ok=exist_ok)


# ============================================================================
# Утилиты для работы с уровнями
# ============================================================================


def get_levels_directory() -> str:
    """
    Возвращает путь к директории с сохраненными уровнями.

    Returns:
        Путь к директории уровней
    """
    if not getattr(sys, "frozen", False):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        src_dir = os.path.dirname(current_dir)
        return os.path.join(src_dir, ".resources")
    return os.path.dirname(sys.executable)


def get_level_file_path(level_id: str = "default") -> str:
    """
    Возвращает путь к файлу настроек уровня.

    Args:
        level_id: Идентификатор уровня

    Returns:
        Путь к файлу настроек уровня
    """
    levels_dir = get_levels_directory()
    return os.path.join(levels_dir, f"level_{level_id}.json")
