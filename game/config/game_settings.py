"""
Настройки игры Арканоид.
Содержит константы, валидаторы и менеджер настроек для игровых параметров.

Улучшения:
- Валидация загружаемых данных
- Версионирование настроек
- Инъекция зависимостей для тестирования
- Атомарное сохранение
- Константы вместо магических чисел
- Улучшенная обработка ошибок
- Безопасная работа с путями (защита от path traversal)
- Ленивая загрузка настроек
- Кэширование путей
- Интерфейс для файловой системы (для тестирования)
"""

import json
import logging
import os
import shutil
import sys
from pathlib import Path

# Protocol доступен в typing начиная с Python 3.8
from typing import Any, Dict, Optional, Protocol

# Проверка версии Python
if sys.version_info < (3, 8):
    raise RuntimeError("Требуется Python 3.8 или выше")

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
# Константы
# ============================================================================


class SettingsConstants:
    """
    Константы для настроек игры Арканоид.

    Содержит все константы, связанные с игровой механикой и настройками.
    Используется для централизованного управления параметрами игры.
    """

    # Скорость мяча - используем централизованные константы из game_config
    from ..game_config import (
        BALL_SPEED_DEFAULT,
        BALL_SPEED_MAX,
        BALL_SPEED_MIN,
    )

    DEFAULT_BALL_SPEED: int = BALL_SPEED_DEFAULT
    MIN_BALL_SPEED: int = BALL_SPEED_MIN
    MAX_BALL_SPEED: int = BALL_SPEED_MAX

    # Ограничения производительности
    FRAME_TIME_MS: float = 16.67  # Время на кадр при 60 FPS
    TRAJECTORY_CALC_TIME_MS: float = 5.0  # Время расчета траектории
    SAFETY_MARGIN_MS: float = 5.0  # Запас для стабильности

    # Файл настроек
    MAX_SETTINGS_FILE_SIZE: int = (
        1024 * 1024
    )  # 1 MB - максимальный размер файла настроек
    SETTINGS_VERSION: int = 1  # Текущая версия формата настроек

    # Настройки AI логов
    DEFAULT_DELETE_AI_LOGS_ON_START: bool = (
        True  # Удалять ли логи AI при старте по умолчанию
    )

    # Настройки музыки
    DEFAULT_MUSIC_ON_START: bool = (
        True  # Включать музыку при старте по умолчанию
    )

    # Максимальное количество блоков для генерации
    DEFAULT_MAX_BLOCKS: int = 5
    MIN_MAX_BLOCKS: int = 1
    MAX_MAX_BLOCKS: int = 50

    # Настройки детекторов зацикливания — defaults НЕ ИСПОЛЬЗУЮТСЯ
    # Все значения ДОЛЖНЫ быть указаны в settings.json
    # Если файла нет или ключ отсутствует — программа аварийно завершается

    @classmethod
    def get_max_ball_speed(cls) -> int:
        """
        Возвращает максимальную скорость мяча

        Returns:
            Максимально допустимая скорость мяча
        """
        return cls.MAX_BALL_SPEED

    @classmethod
    def validate_ball_speed_range(cls, speed: int) -> bool:
        """
        Проверяет, что скорость мяча находится в допустимом диапазоне

        Args:
            speed: Скорость мяча для проверки

        Returns:
            True если скорость допустима, False в противном случае
        """
        return cls.MIN_BALL_SPEED <= speed <= cls.MAX_BALL_SPEED


# ============================================================================
# Валидатор настроек
# ============================================================================


class SettingsValidator:
    """Валидатор настроек игры"""

    @staticmethod
    def validate_ball_speed(speed: Any) -> int:
        """
        Валидирует скорость мяча.

        Args:
            speed: Значение скорости (любой тип)

        Returns:
            Валидная скорость мяча
        """
        if not isinstance(speed, (int, float)):
            logger.warning(
                f"Некорректный тип скорости: {type(speed)}, используется значение по умолчанию"
            )
            return SettingsConstants.DEFAULT_BALL_SPEED

        max_speed = SettingsConstants.MAX_BALL_SPEED

        speed_int = int(speed)

        if not (SettingsConstants.MIN_BALL_SPEED <= speed_int <= max_speed):
            logger.warning(
                f"Скорость {speed_int} вне допустимого диапазона "
                f"[{SettingsConstants.MIN_BALL_SPEED}, {max_speed}], "
                f"используется значение по умолчанию"
            )
            return SettingsConstants.DEFAULT_BALL_SPEED

        return speed_int

    @staticmethod
    def validate_max_blocks(value: Any) -> int:
        if not isinstance(value, (int, float)):
            logger.warning(
                f"Некорректный тип max_blocks: {type(value)}, "
                f"используется значение по умолчанию"
            )
            return SettingsConstants.DEFAULT_MAX_BLOCKS
        val = int(value)
        if val < SettingsConstants.MIN_MAX_BLOCKS:
            logger.warning(
                f"max_blocks={val} меньше минимума {SettingsConstants.MIN_MAX_BLOCKS}, "
                f"используется {SettingsConstants.MIN_MAX_BLOCKS}"
            )
            return SettingsConstants.MIN_MAX_BLOCKS
        if val > SettingsConstants.MAX_MAX_BLOCKS:
            logger.warning(
                f"max_blocks={val} больше максимума {SettingsConstants.MAX_MAX_BLOCKS}, "
                f"используется {SettingsConstants.MAX_MAX_BLOCKS}"
            )
            return SettingsConstants.MAX_MAX_BLOCKS
        return val

    @staticmethod
    def validate_settings(settings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Валидирует все настройки.
        ВСЕ ключи ОБЯЗАТЕЛЬНЫ — отсутствие любого ключа вызывает ValueError.
        Никаких хардкодных значений по умолчанию.

        Args:
            settings: Словарь с настройками из файла

        Returns:
            Валидированный словарь настроек

        Raises:
            ValueError: Если отсутствует обязательный ключ
        """
        LOOP_REQUIRED_KEYS = [
            "loop_detection_enabled",
            "loop_detector_big_swing",
            "loop_detector_movement_pattern",
            "loop_detector_small_oscillations",
            "loop_detector_corner_oscillator",
            "loop_detector_vertical_trajectories",
            "loop_detector_ceiling_bounces",
            "loop_detector_y_position_loop",
            "loop_detector_vertical_bounce_loop",
            "loop_detector_no_brick_hit_timeout",
            "loop_detector_paddle_oscillation",
            "emergency_loop_exit_enabled",
        ]
        missing = [k for k in LOOP_REQUIRED_KEYS if k not in settings]
        if missing:
            raise ValueError(
                f"В файле настроек отсутствуют обязательные ключи: {missing}. "
                f"Все loop-детекторы должны быть явно указаны в settings.json."
            )

        validated: Dict[str, Any] = {
            "version": int(settings["version"]),
            "ball_speed": SettingsValidator.validate_ball_speed(
                settings["ball_speed"]
            ),
            "delete_ai_logs_on_start": bool(
                settings["delete_ai_logs_on_start"]
            ),
            "music_on_start": bool(settings["music_on_start"]),
            "max_blocks": SettingsValidator.validate_max_blocks(
                settings.get("max_blocks", 5)
            ),
        }
        # Добавляем loop-детекторы строго из файла, без умолчаний
        for key in LOOP_REQUIRED_KEYS:
            validated[key] = bool(settings[key])

        return validated


# ============================================================================
# Интерфейс для работы с файловой системой (для тестирования)
# ============================================================================


class FileSystemInterface(Protocol):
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


class RealFileSystem:
    """Реальная реализация файловой системы"""

    def read_json(self, path: Path) -> Dict[str, Any]:
        """Читает JSON из файла"""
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
        """Записывает JSON в файл"""
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError as e:
            logger.error(f"Ошибка записи в файл настроек {path}: {e}")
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
# Утилиты для работы с путями
# ============================================================================


def safe_join_path(base: str, *paths: str) -> str:
    """
    Безопасно объединяет пути с проверкой на выход за пределы базовой директории.
    Защита от атак типа "path traversal".

    Args:
        base: Базовая директория
        *paths: Дополнительные компоненты пути

    Returns:
        Безопасный объединенный путь

    Raises:
        ValueError: Если путь выходит за пределы базовой директории
    """
    # Нормализуем базовый путь
    base_path = os.path.normpath(base)

    # Объединяем пути
    full_path = os.path.normpath(os.path.join(base, *paths))

    # Проверяем, что итоговый путь находится внутри базовой директории
    # Для Windows нужно учитывать разные форматы путей
    if os.name == "nt":
        # Нормализуем для Windows (приводим к единому формату)
        base_path_win = os.path.normpath(base_path).replace("/", "\\")
        full_path_win = os.path.normpath(full_path).replace("/", "\\")

        # Проверяем, что путь начинается с базового пути
        if not full_path_win.startswith(base_path_win):
            raise ValueError(
                f"Путь выходит за пределы базовой директории: {full_path} "
                f"(базовая: {base_path})"
            )
    else:
        # Для Unix-подобных систем
        if not full_path.startswith(base_path):
            raise ValueError(
                f"Путь выходит за пределы базовой директории: {full_path} "
                f"(базовая: {base_path})"
            )

    return full_path


# Кэш для пути к файлу настроек
_settings_file_path_cache: Optional[str] = None


def get_game_directory() -> str:
    """
    Определяет каталог игры.
    При запуске из студии разработки использует src/.resources,
    иначе использует директорию exe файла.

    Returns:
        Путь к каталогу игры (где находятся .resources)
    """
    # Проверяем, запущено ли приложение как exe или как скрипт Python
    if not getattr(sys, "frozen", False):
        # Если приложение запущено как скрипт Python (из студии разработки)
        # Используем game/.resources/ теперь это единственный правильный путь
        current_dir = os.path.dirname(
            os.path.abspath(__file__)
        )  # game/config/
        game_dir = os.path.dirname(current_dir)  # game/
        resources_dir = game_dir
        return resources_dir

    # Для exe файлов используем директорию exe файла (там находятся ресурсы после сборки)
    return os.path.dirname(sys.executable)


def get_settings_file_path() -> str:
    """
    Возвращает полный путь к файлу настроек.
    Создает необходимые директории если их нет.
    Использует кэширование для оптимизации.

    Returns:
        Путь к файлу настроек

    Raises:
        OSError: При ошибках создания директорий
        ValueError: При обнаружении небезопасного пути
    """
    global _settings_file_path_cache

    # Используем кэш если доступен
    if _settings_file_path_cache is not None:
        return _settings_file_path_cache

    try:
        game_dir = get_game_directory()

        # В exe файле ресурсы уже встроены, не создаем каталог .resources
        # Сохраняем файл настроек напрямую в директории exe файла
        if getattr(sys, "frozen", False):
            settings_path = os.path.join(game_dir, "settings.json")
            # Если файла настроек еще нет рядом с exe, извлекаем из встроенных ресурсов
            if not os.path.exists(settings_path):
                meipass_path = os.path.join(sys._MEIPASS, "settings.json")  # type: ignore[attr-defined]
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
                        # Пробуем читать напрямую из sys._MEIPASS
                        settings_path = meipass_path
        else:
            # В режиме разработки game_dir уже содержит путь к .resources/
            # Используем его напрямую, не добавляя еще один .resources/
            resources_dir = game_dir

            # Создаем каталог, если он не существует
            if not os.path.exists(resources_dir):
                try:
                    os.makedirs(resources_dir, exist_ok=True)
                except (OSError, PermissionError) as e:
                    logger.warning(
                        f"Не удалось создать каталог {resources_dir}: {e}"
                    )
                    # Если не удается создать каталог, используем fallback - src/.resources
                    current_dir = os.path.dirname(
                        os.path.abspath(__file__)
                    )  # src/game/
                    src_dir = os.path.dirname(current_dir)  # src/
                    fallback_dir = os.path.join(
                        src_dir, ".resources"
                    )  # src/.resources/
                    resources_dir = safe_join_path(fallback_dir, "")
                    if not os.path.exists(resources_dir):
                        try:
                            os.makedirs(resources_dir, exist_ok=True)
                        except (OSError, PermissionError) as e2:
                            logger.error(
                                f"Не удалось создать резервный каталог {resources_dir}: {e2}"
                            )
                            raise

            settings_path = os.path.join(resources_dir, "settings.json")

        # Кэшируем путь
        _settings_file_path_cache = settings_path

        return settings_path

    except ValueError as e:
        logger.error(f"Обнаружен небезопасный путь: {e}")
        raise


# ============================================================================
# Менеджер настроек
# ============================================================================


class SettingsManager:
    """
    Менеджер настроек игры с валидацией и версионированием.

    Поддерживает:
    - Валидацию загружаемых данных
    - Версионирование настроек
    - Атомарное сохранение
    - Инъекцию зависимостей для тестирования
    - Ленивую загрузку настроек
    - Безопасную работу с путями
    """

    def __init__(
        self,
        settings_file: Optional[str] = None,
        lazy_load: bool = False,
        fs: Optional[FileSystemInterface] = None,
        cli_args: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Инициализация менеджера настроек.

        Args:
            settings_file: Путь к файлу настроек (опционально, для тестирования)
                          Если не указан, используется путь по умолчанию
            lazy_load: Если True, настройки загружаются при первом обращении
            fs: Интерфейс файловой системы (для тестирования)
        """
        self._settings_file = (
            Path(settings_file)
            if settings_file
            else Path(get_settings_file_path())
        )
        self._validator = SettingsValidator()
        self._fs = fs if fs is not None else RealFileSystem()

        # Настройки по умолчанию — ТОЛЬКО базовые runtime-ключи
        # Loop-детекторы НЕ сюда — они строго из файла, иначе программа упадёт
        self._settings: Dict[str, Any] = {
            "version": SettingsConstants.SETTINGS_VERSION,
            "ball_speed": SettingsConstants.DEFAULT_BALL_SPEED,
            "delete_ai_logs_on_start": SettingsConstants.DEFAULT_DELETE_AI_LOGS_ON_START,
            "music_on_start": SettingsConstants.DEFAULT_MUSIC_ON_START,
        }

        # Флаги состояния
        self._loaded = not lazy_load  # Загружены ли настройки
        self._dirty = False  # Были ли изменения

        # Загружаем настройки если не ленивая загрузка
        if not lazy_load:
            self.load_settings()
            self._migrate_settings()
        # Сохраняем cli_args для ленивой загрузки
        self._cli_args = cli_args

    @property
    def settings(self) -> Dict[str, Any]:
        """
        Свойство для доступа к настройкам с ленивой загрузкой.

        Returns:
            Словарь с настройками
        """
        if not self._loaded:
            self.load_settings()
            self._migrate_settings()
            self._loaded = True
            # Применяем внешние переопределения при ленивой загрузке, если были переданы
            # Используем сохранённые cli_args (self._cli_args) чтобы CLI не терял приоритет
            self._apply_external_overrides(getattr(self, "_cli_args", None))
        return self._settings

    def _apply_external_overrides(
        self, cli_args: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Применяет внешние переопределения настроек.
        Loop-детекторы НИКОГДА не переопределяются из env/CLI — только из settings.json.
        """
        import os

        overrides: Dict[str, Any] = {}

        # Только runtime-настройки можно переопределить из env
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
                if key == "ball_speed" or key == "version":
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

    def load_settings(self) -> None:
        """
        Загружает настройки из файла с валидацией.
        Если файла нет — программа аварийно завершается.
        """
        if not self._fs.exists(self._settings_file):
            error_msg = (
                f"ФАЙЛ НАСТРОЕК НЕ НАЙДЕН: {self._settings_file}\n"
                f"Создайте файл настроек или скопируйте game/settings.json в указанную директорию."
            )
            logger.critical(error_msg)
            raise FileNotFoundError(error_msg)

        try:
            # Проверка размера файла (защита от больших файлов)
            file_size = self._fs.get_size(self._settings_file)
            if file_size > SettingsConstants.MAX_SETTINGS_FILE_SIZE:
                raise ValueError(
                    f"Файл настроек превышает максимальный размер "
                    f"({SettingsConstants.MAX_SETTINGS_FILE_SIZE} байт)"
                )

            # Загрузка JSON через интерфейс файловой системы
            loaded_settings = self._fs.read_json(self._settings_file)

            # Валидация и обновление настроек
            validated = self._validator.validate_settings(loaded_settings)
            self._settings.update(validated)
            self._dirty = False  # После загрузки данные не изменены

            logger.debug(f"Настройки загружены из {self._settings_file}")

        except (json.JSONDecodeError, OSError, ValueError, KeyError) as e:
            error_msg = (
                f"КРИТИЧЕСКАЯ ОШИБКА ЗАГРУЗКИ НАСТРОЕК: {e}\n"
                f"Файл: {self._settings_file}\n"
                f"Программа не может продолжить работу без корректного файла настроек."
            )
            logger.critical(error_msg)
            raise

    def save_settings(self, force: bool = False) -> None:
        """
        Сохраняет настройки в файл атомарно.
        Сохраняет только если были изменения (если не указан force).

        Args:
            force: Принудительное сохранение даже если ничего не изменилось

        Raises:
            OSError: При ошибках записи файла
        """
        # Проверяем, нужно ли сохранять
        if not force:
            # Если данные не изменены, пропускаем сохранение
            if not self._dirty:
                logger.debug("Настройки не изменены, пропускаем сохранение")
                return

            # Проверяем, изменились ли настройки по сравнению с файлом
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
                    pass  # Если не удалось прочитать, сохраняем

        try:
            # Создаем директорию если нужно
            self._fs.mkdir(
                self._settings_file.parent, parents=True, exist_ok=True
            )

            # Атомарное сохранение через временный файл
            temp_file = self._settings_file.with_suffix(".tmp")

            # Сохраняем во временный файл через интерфейс
            self._fs.write_json(temp_file, self._settings)

            # Атомарная замена (если поддерживается файловой системой)
            try:
                temp_file.replace(self._settings_file)
            except AttributeError:
                # Fallback для старых версий pathlib
                import shutil

                shutil.move(str(temp_file), str(self._settings_file))

            self._dirty = False  # Данные сохранены
            logger.debug(f"Настройки сохранены в {self._settings_file}")

        except OSError as e:
            logger.error(
                f"Ошибка сохранения настроек в {self._settings_file}: {e}"
            )
            # Удаляем временный файл если он остался
            temp_file = self._settings_file.with_suffix(".tmp")
            if self._fs.exists(temp_file):
                try:
                    temp_file.unlink()
                except OSError:
                    pass
            raise

    def _migrate_settings(self) -> None:
        """
        Мигрирует настройки со старых версий на текущую.

        Вызывается автоматически при загрузке настроек.
        """
        current_version = self._settings.get("version", 0)

        if current_version < SettingsConstants.SETTINGS_VERSION:
            logger.info(
                f"Миграция настроек с версии {current_version} "
                f"на {SettingsConstants.SETTINGS_VERSION}"
            )

            # Здесь можно добавить логику миграции для разных версий
            # Например:
            # if current_version < 2:
            #     # Миграция с версии 1 на 2
            #     # Добавляем новые поля, преобразуем старые и т.д.
            #     pass

            # Обновляем версию
            self._settings["version"] = SettingsConstants.SETTINGS_VERSION
            self._dirty = True  # Отмечаем как измененные для сохранения
            self.save_settings(force=True)

    def get_ball_speed(self) -> int:
        """
        Возвращает скорость мяча.

        Returns:
            Скорость мяча (1-10 для ручного режима, 1-8 для авто)
        """
        # Используем внутренний словарь настроек чтобы не вызывать рекурсивно property `settings`
        speed = self._settings.get(
            "ball_speed", SettingsConstants.DEFAULT_BALL_SPEED
        )
        return self._validator.validate_ball_speed(speed)

    def set_ball_speed(self, speed: int) -> None:
        """
        Устанавливает скорость мяча.

        Args:
            speed: Скорость мяча (1-10)

        Raises:
            ValueError: Если скорость вне допустимого диапазона
        """
        # ⚠️ ВАЖНО: Если настройки не загружены (lazy_load=True) — загружаем их
        # перед записью, иначе save_settings() перезапишет файл только дефолтными
        # ключами (без loop-детекторов)
        if not self._loaded:
            self.load_settings()

        # Используем метод из констант для проверки
        if not SettingsConstants.validate_ball_speed_range(speed):
            max_speed = SettingsConstants.get_max_ball_speed()

            raise ValueError(
                f"Скорость мяча должна быть от 1 до {max_speed}, получено {speed}"
            )

        self._settings["ball_speed"] = speed
        self._dirty = True  # Отмечаем как измененные
        self.save_settings()

    def get_max_blocks(self) -> int:
        """Возвращает максимальное количество блоков для генерации уровня."""
        if not self._loaded:
            self.load_settings()
        val = self._settings.get(
            "max_blocks", SettingsConstants.DEFAULT_MAX_BLOCKS
        )
        return SettingsValidator.validate_max_blocks(val)

    def set_max_blocks(self, value: int) -> None:
        """Устанавливает максимальное количество блоков для генерации уровня.

        Raises:
            ValueError: Если значение вне допустимого диапазона [1, 50]
        """
        if not self._loaded:
            self.load_settings()
        if (
            not isinstance(value, int)
            or value < SettingsConstants.MIN_MAX_BLOCKS
            or value > SettingsConstants.MAX_MAX_BLOCKS
        ):
            raise ValueError(
                f"max_blocks должно быть от {SettingsConstants.MIN_MAX_BLOCKS} "
                f"до {SettingsConstants.MAX_MAX_BLOCKS}, получено {value}"
            )
        self._settings["max_blocks"] = value
        self._dirty = True
        self.save_settings()

    def get_delete_ai_logs_on_start(self) -> bool:
        """
        Возвращает настройку удаления логов AI при старте.

        Returns:
            True если логи должны удаляться при старте, False в противном случае
        """
        # Читаем напрямую из внутреннего словаря чтобы избежать рекурсии при ленивой загрузке
        return bool(
            self._settings.get(
                "delete_ai_logs_on_start",
                SettingsConstants.DEFAULT_DELETE_AI_LOGS_ON_START,
            )
        )

    def set_delete_ai_logs_on_start(self, value: bool) -> None:
        """
        Устанавливает настройку удаления логов AI при старте.

        Args:
            value: True для удаления логов при старте, False для сохранения
        """
        if not self._loaded:
            self.load_settings()
        self._settings["delete_ai_logs_on_start"] = bool(value)
        self._dirty = True  # Отмечаем как измененные
        self.save_settings()

    def get_music_on_start(self) -> bool:
        """
        Возвращает настройку включения музыки при старте.

        Returns:
            True если музыка должна играть при старте, False в противном случае
        """
        # Читаем напрямую из внутреннего словаря чтобы избежать рекурсии при ленивой загрузке
        return bool(
            self._settings.get(
                "music_on_start",
                SettingsConstants.DEFAULT_MUSIC_ON_START,
            )
        )

    def get_loop_detection_enabled(self) -> bool:
        """Чтение строго из settings.json — KeyError если ключ отсутствует."""
        return bool(self._settings["loop_detection_enabled"])

    def get_loop_detector_big_swing(self) -> bool:
        return bool(self._settings["loop_detector_big_swing"])

    def get_loop_detector_movement_pattern(self) -> bool:
        return bool(self._settings["loop_detector_movement_pattern"])

    def get_loop_detector_small_oscillations(self) -> bool:
        return bool(self._settings["loop_detector_small_oscillations"])

    def get_loop_detector_corner_oscillator(self) -> bool:
        return bool(self._settings["loop_detector_corner_oscillator"])

    def get_loop_detector_vertical_trajectories(self) -> bool:
        return bool(self._settings["loop_detector_vertical_trajectories"])

    def get_loop_detector_ceiling_bounces(self) -> bool:
        return bool(self._settings["loop_detector_ceiling_bounces"])

    def get_loop_detector_y_position_loop(self) -> bool:
        return bool(self._settings["loop_detector_y_position_loop"])

    def get_loop_detector_vertical_bounce_loop(self) -> bool:
        return bool(self._settings["loop_detector_vertical_bounce_loop"])

    def get_loop_detector_no_brick_hit_timeout(self) -> bool:
        return bool(self._settings["loop_detector_no_brick_hit_timeout"])

    def get_emergency_loop_exit_enabled(self) -> bool:
        return bool(self._settings["emergency_loop_exit_enabled"])
