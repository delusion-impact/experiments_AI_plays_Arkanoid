"""Методы загрузки/сохранения/миграции SettingsManager."""

import json
import logging
from typing import Any, Dict

from .settings_constants import SettingsConstants

logger = logging.getLogger(__name__)


class SettingsManagerIO:
    """Миксин для IO-операций SettingsManager (load/save/migrate)."""

    def load_settings(self) -> None:
        if not self._fs.exists(self._settings_file):
            error_msg = (
                f"ФАЙЛ НАСТРОЕК НЕ НАЙДЕН: {self._settings_file}\n"
                f"Создайте файл настроек или скопируйте "
                f"game/settings.json в указанную директорию."
            )
            logger.critical(error_msg)
            raise FileNotFoundError(error_msg)

        try:
            file_size = self._fs.get_size(self._settings_file)
            if file_size > SettingsConstants.MAX_SETTINGS_FILE_SIZE:
                raise ValueError(
                    f"Файл настроек превышает максимальный размер "
                    f"({SettingsConstants.MAX_SETTINGS_FILE_SIZE} байт)"
                )

            loaded_settings = self._fs.read_json(self._settings_file)
            validated = self._validator.validate_settings(loaded_settings)
            self._settings.update(validated)
            self._dirty = False

            logger.debug(f"Настройки загружены из {self._settings_file}")

        except (json.JSONDecodeError, OSError, ValueError, KeyError) as e:
            error_msg = (
                f"КРИТИЧЕСКАЯ ОШИБКА ЗАГРУЗКИ НАСТРОЕК: {e}\n"
                f"Файл: {self._settings_file}\n"
                f"Программа не может продолжить работу "
                f"без корректного файла настроек."
            )
            logger.critical(error_msg)
            raise

    def save_settings(self, force: bool = False) -> None:
        if not force:
            if not self._dirty:
                logger.debug(
                    "Настройки не изменены, пропускаем сохранение"
                )
                return

            if self._fs.exists(self._settings_file):
                try:
                    existing = self._fs.read_json(self._settings_file)
                    if existing == self._settings:
                        logger.debug(
                            "Настройки не изменились, пропускаем сохранение"
                        )
                        self._dirty = False
                        return
                except (OSError, json.JSONDecodeError):
                    pass

        try:
            self._fs.mkdir(
                self._settings_file.parent, parents=True, exist_ok=True
            )

            temp_file = self._settings_file.with_suffix(".tmp")
            self._fs.write_json(temp_file, self._settings)

            try:
                temp_file.replace(self._settings_file)
            except AttributeError:
                import shutil
                shutil.move(str(temp_file), str(self._settings_file))

            self._dirty = False
            logger.debug(f"Настройки сохранены в {self._settings_file}")

        except OSError as e:
            logger.error(
                f"Ошибка сохранения настроек "
                f"в {self._settings_file}: {e}"
            )
            temp_file = self._settings_file.with_suffix(".tmp")
            if self._fs.exists(temp_file):
                try:
                    temp_file.unlink()
                except OSError:
                    pass
            raise

    def _migrate_settings(self) -> None:
        current_version = self._settings.get("version", 0)

        if current_version < SettingsConstants.SETTINGS_VERSION:
            logger.info(
                f"Миграция настроек с версии {current_version} "
                f"на {SettingsConstants.SETTINGS_VERSION}"
            )
            self._settings["version"] = SettingsConstants.SETTINGS_VERSION
            self._dirty = True
            self.save_settings(force=True)
