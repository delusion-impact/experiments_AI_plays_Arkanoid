"""
Настройки уровней для игры Арканоид.
Содержит менеджер настроек уровней с валидацией и версионированием.

Ре-экспортирует классы и функции из level_settings_data.py
для обратной совместимости.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from game.config.level_settings_data import (
    LevelFileSystemInterface,
    LevelRealFileSystem,
    LevelSettingsConstants,
    LevelSettingsValidator,
    get_level_file_path,
)

logger = logging.getLogger(__name__)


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
            "min_distance_to_paddle":
                LevelSettingsConstants.DEFAULT_MIN_DISTANCE_TO_PADDLE,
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

            logger.debug(
                f"Настройки уровня загружены из {self._level_file}"
            )

        except json.JSONDecodeError as e:
            logger.warning(
                "Ошибка парсинга JSON в файле настроек уровня "
                f"{self._level_file}: {e}"
            )
        except OSError as e:
            logger.error(
                "Ошибка доступа к файлу настроек уровня "
                f"{self._level_file}: {e}"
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
            logger.debug(
                f"Настройки уровня сохранены в {self._level_file}"
            )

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
