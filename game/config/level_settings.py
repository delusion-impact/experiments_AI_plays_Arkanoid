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
from typing import Any, Dict, Optional, Protocol

# Настройка логирования
logger = logging.getLogger(__name__)
if logger.level == logging.NOTSET:
    try:
        try:
            from ai.logging_config import (
                get_log_level,  # type: ignore[import-untyped]
            )
        except ImportError:
            import os
            import sys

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
    """Протокол для работы с файловой системой (для тестирования и mock-объектов)"""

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


# ============================================================================
# Менеджер настроек уровней
# ============================================================================


class LevelSettingsManager:
    """
    Менеджер настроек уровней с валидацией и версионированием.

    Поддерживает:
    - Валидацию загружаемых данных
    - Версионирование настроек уровней
    - Сохранение/загрузку настроек уровней
    - Инъекцию зависимостей для тестирования
    """

    def __init__(
        self,
        level_id: str = "default",
        fs: Optional[LevelFileSystemInterface] = None,
    ) -> None:
        """
        Инициализация менеджера настроек уровней.

        Args:
            level_id: Идентификатор уровня
            fs: Интерфейс файловой системы (для тестирования)
        """
        self._level_id = level_id
        self._level_file = Path(get_level_file_path(level_id))
        self._validator = LevelSettingsValidator()
        self._fs = fs if fs is not None else LevelRealFileSystem()

        # Настройки по умолчанию
        self._settings: Dict[str, Any] = {
            "version": LevelSettingsConstants.LEVEL_SETTINGS_VERSION,
            "difficulty": LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY,
            "brick_count": LevelSettingsConstants.DEFAULT_BRICK_COUNT,
            "min_distance_to_paddle": LevelSettingsConstants.DEFAULT_MIN_DISTANCE_TO_PADDLE,
            "level_seed": LevelSettingsConstants.DEFAULT_LEVEL_SEED,
        }

        self._loaded = False
        self._dirty = False

    @property
    def settings(self) -> Dict[str, Any]:
        """Свойство для доступа к настройкам."""
        if not self._loaded:
            self.load_settings()
            self._loaded = True
        return self._settings

    def load_settings(self) -> None:
        """Загружает настройки уровня из файла."""
        if not self._fs.exists(self._level_file):
            logger.debug(
                f"Файл настроек уровня не существует: {self._level_file}"
            )
            return

        try:
            file_size = self._fs.get_size(self._level_file)
            if file_size > LevelSettingsConstants.MAX_LEVEL_FILE_SIZE:
                logger.error(
                    f"Файл настроек уровня слишком большой: {file_size} байт"
                )
                return

            loaded_settings = self._fs.read_json(self._level_file)
            validated = self._validator.validate_level_settings(
                loaded_settings
            )
            self._settings.update(validated)
            self._dirty = False

            logger.debug(f"Настройки уровня загружены из {self._level_file}")

        except json.JSONDecodeError as e:
            logger.warning(
                f"Ошибка парсинга JSON в файле настроек уровня {self._level_file}: {e}"
            )
        except OSError as e:
            logger.error(
                f"Ошибка доступа к файлу настроек уровня {self._level_file}: {e}"
            )

    def save_settings(self, force: bool = False) -> None:
        """Сохраняет настройки уровня в файл."""
        if not force and not self._dirty:
            return

        try:
            self._fs.mkdir(
                self._level_file.parent, parents=True, exist_ok=True
            )
            temp_file = self._level_file.with_suffix(".tmp")
            self._fs.write_json(temp_file, self._settings)

            try:
                temp_file.replace(self._level_file)
            except AttributeError:
                import shutil

                shutil.move(str(temp_file), str(self._level_file))

            self._dirty = False
            logger.debug(f"Настройки уровня сохранены в {self._level_file}")

        except OSError as e:
            logger.error(f"Ошибка сохранения настроек уровня: {e}")
            raise

    def get_difficulty(self) -> int:
        """Возвращает сложность уровня."""
        return self.settings.get(
            "difficulty", LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY
        )

    def set_difficulty(self, difficulty: int) -> None:
        """Устанавливает сложность уровня."""
        validated = self._validator.validate_difficulty(difficulty)
        self._settings["difficulty"] = validated
        self._dirty = True
        self.save_settings()

    def get_brick_count(self) -> int:
        """Возвращает количество кирпичей."""
        return self.settings.get(
            "brick_count", LevelSettingsConstants.DEFAULT_BRICK_COUNT
        )

    def set_brick_count(self, count: int) -> None:
        """Устанавливает количество кирпичей."""
        validated = self._validator.validate_brick_count(count)
        self._settings["brick_count"] = validated
        self._dirty = True
        self.save_settings()

    def get_min_distance_to_paddle(self) -> int:
        """Возвращает минимальное расстояние до платформы."""
        return self.settings.get(
            "min_distance_to_paddle",
            LevelSettingsConstants.DEFAULT_MIN_DISTANCE_TO_PADDLE,
        )

    def set_min_distance_to_paddle(self, distance: int) -> None:
        """Устанавливает минимальное расстояние до платформы."""
        self._settings["min_distance_to_paddle"] = int(distance)
        self._dirty = True
        self.save_settings()

    def get_level_seed(self) -> int:
        """Возвращает seed для генерации уровня."""
        return self.settings.get(
            "level_seed", LevelSettingsConstants.DEFAULT_LEVEL_SEED
        )

    def set_level_seed(self, seed: int) -> None:
        """Устанавливает seed для генерации уровня."""
        self._settings["level_seed"] = int(seed)
        self._dirty = True
        self.save_settings()

