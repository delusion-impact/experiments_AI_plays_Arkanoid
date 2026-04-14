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
import sys
from pathlib import Path
from typing import Dict, Any, Optional

# Protocol доступен в typing начиная с Python 3.8
from typing import Protocol

# Проверка версии Python
if sys.version_info < (3, 8):
    raise RuntimeError("Требуется Python 3.8 или выше")

# Настройка логирования
logger = logging.getLogger(__name__)
if logger.level == logging.NOTSET:
    try:
        try:
            from ai.logging_config import get_log_level  # type: ignore[import-untyped]
        except ImportError:
            import sys
            import os

            ai_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "ai"
            )
            if ai_path not in sys.path:
                sys.path.insert(0, ai_path)
            from logging_config import get_log_level  # type: ignore[import-untyped]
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
    from ..game_config import BALL_SPEED_DEFAULT, BALL_SPEED_MIN, BALL_SPEED_MAX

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
    DEFAULT_MUSIC_ON_START: bool = True  # Включать музыку при старте по умолчанию

    # Настройки детекторов зацикливания
    DEFAULT_LOOP_DETECTION_ENABLED: bool = True
    DEFAULT_LOOP_DETECTOR_BIG_SWING: bool = True
    DEFAULT_LOOP_DETECTOR_MOVEMENT_PATTERN: bool = True
    DEFAULT_LOOP_DETECTOR_SMALL_OSCILLATIONS: bool = True
    DEFAULT_LOOP_DETECTOR_CORNER_OSCILLATOR: bool = True
    DEFAULT_LOOP_DETECTOR_VERTICAL_TRAJECTORIES: bool = True
    DEFAULT_LOOP_DETECTOR_CEILING_BOUNCES: bool = True
    DEFAULT_LOOP_DETECTOR_Y_POSITION_LOOP: bool = True
    DEFAULT_LOOP_DETECTOR_VERTICAL_BOUNCE_LOOP: bool = True
    DEFAULT_LOOP_DETECTOR_NO_BRICK_HIT_TIMEOUT: bool = True
    DEFAULT_EMERGENCY_LOOP_EXIT_ENABLED: bool = True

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
    def validate_settings(settings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Валидирует все настройки.

        Args:
            settings: Словарь с настройками

        Returns:
            Валидированный словарь настроек
        """
        validated: Dict[str, Any] = {
            "version": int(settings.get("version", SettingsConstants.SETTINGS_VERSION)),
            "ball_speed": SettingsValidator.validate_ball_speed(
                settings.get("ball_speed", SettingsConstants.DEFAULT_BALL_SPEED)
            ),
            "delete_ai_logs_on_start": bool(
                settings.get(
                    "delete_ai_logs_on_start",
                    SettingsConstants.DEFAULT_DELETE_AI_LOGS_ON_START,
                )
            ),
            "music_on_start": bool(
                settings.get(
                    "music_on_start",
                    SettingsConstants.DEFAULT_MUSIC_ON_START,
                )
            ),
            "loop_detection_enabled": bool(
                settings.get(
                    "loop_detection_enabled",
                    SettingsConstants.DEFAULT_LOOP_DETECTION_ENABLED,
                )
            ),
            "loop_detector_big_swing": bool(
                settings.get(
                    "loop_detector_big_swing",
                    SettingsConstants.DEFAULT_LOOP_DETECTOR_BIG_SWING,
                )
            ),
            "loop_detector_movement_pattern": bool(
                settings.get(
                    "loop_detector_movement_pattern",
                    SettingsConstants.DEFAULT_LOOP_DETECTOR_MOVEMENT_PATTERN,
                )
            ),
            "loop_detector_small_oscillations": bool(
                settings.get(
                    "loop_detector_small_oscillations",
                    SettingsConstants.DEFAULT_LOOP_DETECTOR_SMALL_OSCILLATIONS,
                )
            ),
            "loop_detector_corner_oscillator": bool(
                settings.get(
                    "loop_detector_corner_oscillator",
                    SettingsConstants.DEFAULT_LOOP_DETECTOR_CORNER_OSCILLATOR,
                )
            ),
            "loop_detector_vertical_trajectories": bool(
                settings.get(
                    "loop_detector_vertical_trajectories",
                    SettingsConstants.DEFAULT_LOOP_DETECTOR_VERTICAL_TRAJECTORIES,
                )
            ),
            "loop_detector_ceiling_bounces": bool(
                settings.get(
                    "loop_detector_ceiling_bounces",
                    SettingsConstants.DEFAULT_LOOP_DETECTOR_CEILING_BOUNCES,
                )
            ),
            "loop_detector_y_position_loop": bool(
                settings.get(
                    "loop_detector_y_position_loop",
                    SettingsConstants.DEFAULT_LOOP_DETECTOR_Y_POSITION_LOOP,
                )
            ),
            "loop_detector_vertical_bounce_loop": bool(
                settings.get(
                    "loop_detector_vertical_bounce_loop",
                    SettingsConstants.DEFAULT_LOOP_DETECTOR_VERTICAL_BOUNCE_LOOP,
                )
            ),
            "loop_detector_no_brick_hit_timeout": bool(
                settings.get(
                    "loop_detector_no_brick_hit_timeout",
                    SettingsConstants.DEFAULT_LOOP_DETECTOR_NO_BRICK_HIT_TIMEOUT,
                )
            ),
            "emergency_loop_exit_enabled": bool(
                settings.get(
                    "emergency_loop_exit_enabled",
                    SettingsConstants.DEFAULT_EMERGENCY_LOOP_EXIT_ENABLED,
                )
            ),
        }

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

    def mkdir(self, path: Path, parents: bool = True, exist_ok: bool = True) -> None:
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
            logger.error(f"Некорректный JSON формат в файле настроек {path}: {e}")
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

    def mkdir(self, path: Path, parents: bool = True, exist_ok: bool = True) -> None:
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
        current_dir = os.path.dirname(os.path.abspath(__file__))  # game/config/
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
            # В exe файле сохраняем напрямую в директории exe
            settings_path = os.path.join(game_dir, "settings.json")
        else:
            # В режиме разработки game_dir уже содержит путь к .resources/
            # Используем его напрямую, не добавляя еще один .resources/
            resources_dir = game_dir

            # Создаем каталог, если он не существует
            if not os.path.exists(resources_dir):
                try:
                    os.makedirs(resources_dir, exist_ok=True)
                except (OSError, PermissionError) as e:
                    logger.warning(f"Не удалось создать каталог {resources_dir}: {e}")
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
            Path(settings_file) if settings_file else Path(get_settings_file_path())
        )
        self._validator = SettingsValidator()
        self._fs = fs if fs is not None else RealFileSystem()

        # Настройки по умолчанию
        self._settings: Dict[str, Any] = {
            "version": SettingsConstants.SETTINGS_VERSION,
            "ball_speed": SettingsConstants.DEFAULT_BALL_SPEED,
            "delete_ai_logs_on_start": SettingsConstants.DEFAULT_DELETE_AI_LOGS_ON_START,
            "music_on_start": SettingsConstants.DEFAULT_MUSIC_ON_START,
            "loop_detection_enabled": SettingsConstants.DEFAULT_LOOP_DETECTION_ENABLED,
            "loop_detector_big_swing": SettingsConstants.DEFAULT_LOOP_DETECTOR_BIG_SWING,
            "loop_detector_movement_pattern": SettingsConstants.DEFAULT_LOOP_DETECTOR_MOVEMENT_PATTERN,
            "loop_detector_small_oscillations": SettingsConstants.DEFAULT_LOOP_DETECTOR_SMALL_OSCILLATIONS,
            "loop_detector_corner_oscillator": SettingsConstants.DEFAULT_LOOP_DETECTOR_CORNER_OSCILLATOR,
            "loop_detector_vertical_trajectories": SettingsConstants.DEFAULT_LOOP_DETECTOR_VERTICAL_TRAJECTORIES,
            "loop_detector_ceiling_bounces": SettingsConstants.DEFAULT_LOOP_DETECTOR_CEILING_BOUNCES,
            "loop_detector_y_position_loop": SettingsConstants.DEFAULT_LOOP_DETECTOR_Y_POSITION_LOOP,
            "loop_detector_vertical_bounce_loop": SettingsConstants.DEFAULT_LOOP_DETECTOR_VERTICAL_BOUNCE_LOOP,
            "loop_detector_no_brick_hit_timeout": SettingsConstants.DEFAULT_LOOP_DETECTOR_NO_BRICK_HIT_TIMEOUT,
            "emergency_loop_exit_enabled": SettingsConstants.DEFAULT_EMERGENCY_LOOP_EXIT_ENABLED,
        }

        # Флаги состояния
        self._loaded = not lazy_load  # Загружены ли настройки
        self._dirty = False  # Были ли изменения

        # Загружаем настройки если не ленивая загрузка
        if not lazy_load:
            self.load_settings()
            # Мигрируем настройки если нужно
            self._migrate_settings()
            # Создаем файл только если его нет
            if not self._fs.exists(self._settings_file):
                self.save_settings()
        # Сохраняем cli_args чтобы переопределения CLI применялись и после ленивой загрузки
        self._cli_args = cli_args

        # Применяем внешние переопределения (системные переменные / CLI)
        # Приоритет: env vars / cli_args > settings.json > кодовые дефолты
        self._apply_external_overrides(self._cli_args)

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

    def _apply_external_overrides(self, cli_args: Optional[Dict[str, Any]] = None) -> None:
        """
        Применяет внешние переопределения настроек.

        Порядок приоритета (высший → низший):
        1) системные переменные окружения (GAME_*)
        2) переданные CLI-аргументы (как словарь cli_args)
        3) значения из файла `settings.json`

        Примечание: эти переопределения не сохраняются в `settings.json` автоматически —
        они применяются в рантайме. Если нужно персистентно записать переопределения,
        вызывайте `save_settings()` вручную.
        """
        import os

        overrides: Dict[str, Any] = {}

        # Сопоставление переменных окружения → ключи настроек
        env_map = {
            "GAME_BALL_SPEED": "ball_speed",
            "GAME_DELETE_AI_LOGS_ON_START": "delete_ai_logs_on_start",
            "GAME_MUSIC_ON_START": "music_on_start",
            "GAME_SETTINGS_VERSION": "version",
            "GAME_LOOP_DETECTION_ENABLED": "loop_detection_enabled",
            "GAME_LOOP_DETECTOR_BIG_SWING": "loop_detector_big_swing",
            "GAME_LOOP_DETECTOR_MOVEMENT_PATTERN": "loop_detector_movement_pattern",
            "GAME_LOOP_DETECTOR_SMALL_OSCILLATIONS": "loop_detector_small_oscillations",
            "GAME_LOOP_DETECTOR_CORNER_OSCILLATOR": "loop_detector_corner_oscillator",
            "GAME_LOOP_DETECTOR_VERTICAL_TRAJECTORIES": "loop_detector_vertical_trajectories",
            "GAME_LOOP_DETECTOR_CEILING_BOUNCES": "loop_detector_ceiling_bounces",
            "GAME_LOOP_DETECTOR_Y_POSITION_LOOP": "loop_detector_y_position_loop",
            "GAME_LOOP_DETECTOR_VERTICAL_BOUNCE_LOOP": "loop_detector_vertical_bounce_loop",
            "GAME_LOOP_DETECTOR_NO_BRICK_HIT_TIMEOUT": "loop_detector_no_brick_hit_timeout",
            "GAME_EMERGENCY_LOOP_EXIT_ENABLED": "emergency_loop_exit_enabled",
        }

        for env_name, key in env_map.items():
            val = os.getenv(env_name)
            if val is None:
                continue
            try:
                if key == "ball_speed" or key == "version":
                    overrides[key] = int(val)
                elif key in (
                    "delete_ai_logs_on_start", "music_on_start",
                    "loop_detection_enabled", "loop_detector_big_swing",
                    "loop_detector_movement_pattern", "loop_detector_small_oscillations",
                    "loop_detector_corner_oscillator", "loop_detector_vertical_trajectories",
                    "loop_detector_ceiling_bounces", "loop_detector_y_position_loop",
                    "loop_detector_vertical_bounce_loop", "loop_detector_no_brick_hit_timeout",
                    "emergency_loop_exit_enabled"
                ):
                    overrides[key] = val.lower() in ("1", "true", "yes", "on")
                else:
                    overrides[key] = val
            except Exception:
                # Невалидное значение переменной окружения — пропускаем
                continue

        # CLI аргументы (словарь), имеют приоритет над env
        if cli_args:
            for k, v in cli_args.items():
                if k in (
                    "version", "ball_speed", "delete_ai_logs_on_start", "music_on_start",
                    "loop_detection_enabled", "loop_detector_big_swing",
                    "loop_detector_movement_pattern", "loop_detector_small_oscillations",
                    "loop_detector_corner_oscillator", "loop_detector_vertical_trajectories",
                    "loop_detector_ceiling_bounces", "loop_detector_y_position_loop",
                    "loop_detector_vertical_bounce_loop", "loop_detector_no_brick_hit_timeout",
                    "emergency_loop_exit_enabled"
                ):
                    overrides[k] = v

        if not overrides:
            return

        # Валидируем итоговые настройки и применяем поверх существующих
        validated = self._validator.validate_settings({**self._settings, **overrides})
        self._settings.update(validated)
        # Эти изменения применяются в рантайме, помечаем как изменённые, но не сохраняем автоматически
        self._dirty = True

    def load_settings(self) -> None:
        """
        Загружает настройки из файла с валидацией.

        При ошибках использует настройки по умолчанию.
        """
        if not self._fs.exists(self._settings_file):
            logger.debug(f"Файл настроек не существует: {self._settings_file}")
            return

        try:
            # Проверка размера файла (защита от больших файлов)
            file_size = self._fs.get_size(self._settings_file)
            if file_size > SettingsConstants.MAX_SETTINGS_FILE_SIZE:
                logger.error(
                    f"Файл настроек слишком большой: {file_size} байт "
                    f"(максимум: {SettingsConstants.MAX_SETTINGS_FILE_SIZE} байт)"
                )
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

            # Логирование статуса музыки
            music_status = self.get_music_on_start()
            if music_status:
                logger.info("[MUSIC] Музыка при старте ВКЛЮЧЕНО в настройках")
            else:
                logger.info("[MUSIC] Музыка при старте ОТКЛЮЧЕНО в настройках")

        except json.JSONDecodeError as e:
            logger.warning(
                f"Ошибка парсинга JSON в файле настроек {self._settings_file}: {e}. "
                f"Используются настройки по умолчанию"
            )
            # Используем значения по умолчанию
        except OSError as e:
            logger.error(
                f"Ошибка доступа к файлу настроек {self._settings_file}: {e}. "
                f"Используются настройки по умолчанию"
            )
            # Не пробрасываем, используем значения по умолчанию
        except ValueError as e:
            logger.error(
                f"Ошибка валидации настроек: {e}. Используются настройки по умолчанию"
            )
            # Используем значения по умолчанию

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
                        logger.debug("Настройки не изменились, пропускаем сохранение")
                        self._dirty = False
                        return
                except (OSError, json.JSONDecodeError):
                    pass  # Если не удалось прочитать, сохраняем

        try:
            # Создаем директорию если нужно
            self._fs.mkdir(self._settings_file.parent, parents=True, exist_ok=True)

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
            logger.error(f"Ошибка сохранения настроек в {self._settings_file}: {e}")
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
        speed = self._settings.get("ball_speed", SettingsConstants.DEFAULT_BALL_SPEED)
        return self._validator.validate_ball_speed(speed)

    def set_ball_speed(self, speed: int) -> None:
        """
        Устанавливает скорость мяча.

        Args:
            speed: Скорость мяча (1-10)

        Raises:
            ValueError: Если скорость вне допустимого диапазона
        """
        # Используем метод из констант для проверки
        if not SettingsConstants.validate_ball_speed_range(speed):
            max_speed = SettingsConstants.get_max_ball_speed()
            raise ValueError(
                f"Скорость мяча должна быть в диапазоне от "
                f"{SettingsConstants.MIN_BALL_SPEED} до {max_speed}"
            )

        self._settings["ball_speed"] = speed
        self._dirty = True  # Отмечаем как измененные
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
        return bool(
            self._settings.get(
                "loop_detection_enabled",
                SettingsConstants.DEFAULT_LOOP_DETECTION_ENABLED,
            )
        )

    def get_loop_detector_big_swing(self) -> bool:
        return bool(
            self._settings.get(
                "loop_detector_big_swing",
                SettingsConstants.DEFAULT_LOOP_DETECTOR_BIG_SWING,
            )
        )

    def get_loop_detector_movement_pattern(self) -> bool:
        return bool(
            self._settings.get(
                "loop_detector_movement_pattern",
                SettingsConstants.DEFAULT_LOOP_DETECTOR_MOVEMENT_PATTERN,
            )
        )

    def get_loop_detector_small_oscillations(self) -> bool:
        return bool(
            self._settings.get(
                "loop_detector_small_oscillations",
                SettingsConstants.DEFAULT_LOOP_DETECTOR_SMALL_OSCILLATIONS,
            )
        )

    def get_loop_detector_corner_oscillator(self) -> bool:
        return bool(
            self._settings.get(
                "loop_detector_corner_oscillator",
                SettingsConstants.DEFAULT_LOOP_DETECTOR_CORNER_OSCILLATOR,
            )
        )

    def get_loop_detector_vertical_trajectories(self) -> bool:
        return bool(
            self._settings.get(
                "loop_detector_vertical_trajectories",
                SettingsConstants.DEFAULT_LOOP_DETECTOR_VERTICAL_TRAJECTORIES,
            )
        )

    def get_loop_detector_ceiling_bounces(self) -> bool:
        return bool(
            self._settings.get(
                "loop_detector_ceiling_bounces",
                SettingsConstants.DEFAULT_LOOP_DETECTOR_CEILING_BOUNCES,
            )
        )

    def get_loop_detector_y_position_loop(self) -> bool:
        return bool(
            self._settings.get(
                "loop_detector_y_position_loop",
                SettingsConstants.DEFAULT_LOOP_DETECTOR_Y_POSITION_LOOP,
            )
        )

    def get_loop_detector_vertical_bounce_loop(self) -> bool:
        return bool(
            self._settings.get(
                "loop_detector_vertical_bounce_loop",
                SettingsConstants.DEFAULT_LOOP_DETECTOR_VERTICAL_BOUNCE_LOOP,
            )
        )

    def get_loop_detector_no_brick_hit_timeout(self) -> bool:
        return bool(
            self._settings.get(
                "loop_detector_no_brick_hit_timeout",
                SettingsConstants.DEFAULT_LOOP_DETECTOR_NO_BRICK_HIT_TIMEOUT,
            )
        )

    def get_emergency_loop_exit_enabled(self) -> bool:
        return bool(
            self._settings.get(
                "emergency_loop_exit_enabled",
                SettingsConstants.DEFAULT_EMERGENCY_LOOP_EXIT_ENABLED,
            )
        )
