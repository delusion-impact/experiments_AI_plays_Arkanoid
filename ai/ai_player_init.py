"""
Модуль инициализации AIPlayer.

Содержит методы инициализации, валидации и настройки логирования.
"""

import logging
import os
import queue

from .logging_config import get_log_level
from .platform_utils import is_frozen
from .rotating_file_handler import RotatingLinesFileHandler


class AIPlayerInitMixin:
    """Миксин для методов инициализации AIPlayer."""

    _instance_counter = 0  # Счетчик для создания уникальных имен логгеров

    def _validate_dimensions(
        self, screen_width: int, screen_height: int
    ) -> None:
        """
        Валидирует размеры экрана.

        Args:
            screen_width: Ширина экрана для валидации.
            screen_height: Высота экрана для валидации.

        Raises:
            TypeError: Если типы данных некорректны.
            ValueError: Если размеры некорректны.
        """
        if not isinstance(screen_width, int):
            raise TypeError(
                f"screen_width должен быть целым числом, получено: {type(screen_width).__name__}"
            )
        if not isinstance(screen_height, int):
            raise TypeError(
                f"screen_height должен быть целым числом, получено: {type(screen_height).__name__}"
            )
        if screen_width <= 0:
            raise ValueError(
                f"screen_width должен быть положительным, получено: {screen_width}"
            )
        if screen_height <= 0:
            raise ValueError(
                f"screen_height должен быть положительным, получено: {screen_height}"
            )
        if screen_width < 400 or screen_height < 300:
            raise ValueError(
                f"Минимальные размеры экрана: 400x300, получено: {screen_width}x{screen_height}"
            )

    @staticmethod
    def _get_env_bool(key: str, default: bool = True) -> bool:
        """
        Безопасно получает булево значение из переменной окружения.

        Args:
            key: Имя переменной окружения
            default: Значение по умолчанию

        Returns:
            Булево значение
        """
        try:
            value = os.getenv(key, "").strip().lower()
            if not value:
                return default
            return value in ("1", "true", "yes", "on")
        except (AttributeError, TypeError) as e:
            # В случае ошибки возвращаем значение по умолчанию
            # Используем модульный логгер, так как это статический метод
            # Root logger уже настроен через setup_root_logger(), используем его
            logger = logging.getLogger(__name__)
            logger.setLevel(
                get_log_level()
            )  # Убеждаемся что уровень установлен
            logger.debug(
                f"Ошибка при чтении переменной окружения {key}: {e}",
                exc_info=True,
            )
            return default

    @classmethod
    def _cleanup_old_logs(cls, logs_dir: str) -> None:
        """
        Очищает старые логи при запуске программы.
        Удаляет папки с датами, если в настройках установлен флаг delete_ai_logs_on_start.

        Args:
            logs_dir: Базовая директория с логами (logs/)
        """
        try:
            # Проверяем настройку удаления логов
            should_delete = (
                False  # ✅ ИСПРАВЛЕНО: По умолчанию НЕ удаляем логи!
            )
            try:
                from game.settings import SettingsManager

                settings_manager = SettingsManager(lazy_load=False)
                should_delete = settings_manager.get_delete_ai_logs_on_start()
                music_enabled = settings_manager.get_music_on_start()

                # ⛔ Убрано: статус настроек выводится только когда включено
                if not is_frozen():
                    if should_delete:
                        print(
                            "[LOG] Удаление логов при старте ВКЛЮЧЕНО в настройках"
                        )
                    if music_enabled:
                        print(
                            "[MUSIC] Музыка при старте ВКЛЮЧЕНО в настройках"
                        )

            except Exception as e:
                # Если не удалось загрузить настройки, НЕ УДАЛЯЕМ логи по умолчанию!
                should_delete = False
                if not is_frozen():
                    print(
                        f"[LOG] Не удалось загрузить настройки для очистки логов: {e}, используем значение по умолчанию (НЕ удалять)"
                    )

            if not should_delete:
                return

            if not os.path.exists(logs_dir):
                return

            # Удаляем все папки с датами (формат: YYYY-MM-DD_HH-MM-SS)
            import re

            date_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}$")

            deleted_count = 0
            for item in os.listdir(logs_dir):
                item_path = os.path.join(logs_dir, item)
                # Проверяем, является ли это папкой с датой
                if os.path.isdir(item_path) and date_pattern.match(item):
                    try:
                        import shutil

                        shutil.rmtree(item_path)
                        deleted_count += 1
                        if not is_frozen():
                            print(f"[LOG] Удалена папка с логами: {item}")
                    except Exception as e:
                        if not is_frozen():
                            print(
                                f"[LOG] Не удалось удалить папку {item_path}: {e}"
                            )

            if deleted_count > 0 and not is_frozen():
                print(f"[LOG] Удалено папок с логами: {deleted_count}")
        except Exception as e:
            # Не блокируем выполнение при ошибке очистки
            if not is_frozen():
                print(f"[LOG] Ошибка при очистке старых логов: {e}")

    @classmethod
    def _setup_logging(cls) -> logging.Logger:
        """
        Настраивает и возвращает логгер для экземпляра AIPlayer.

        Использует асинхронное логирование через QueueHandler + QueueListener (P0.5.1):
        - Основной игровой цикл pygame продолжает работать синхронно (не блокируется)
        - Логирование обрабатывается в отдельном потоке через QueueListener
        - Файловый writer (RotatingLinesFileHandler) получает записи асинхронно, без блокировки основного потока

        Уровень логирования определяется ТОЛЬКО в logging_config.py через LOG_LEVEL.
        НЕ зависит от параметра debug_mode при создании AIPlayer.

        Returns:
            Настроенный логгер для этого экземпляра
        """
        from .utils.loggers_async import get_async_logging_setup

        # Создаем уникальный логгер для каждого экземпляра
        cls._instance_counter += 1
        logger_name = f"{__name__}.instance_{cls._instance_counter}"
        logger = logging.getLogger(logger_name)

        # Настраиваем асинхронное логирование (P0.5.1 FIX - разблокирует игровой цикл!)
        async_logger = get_async_logging_setup()

        if not logger.handlers:
            # Создаем базовую директорию для логов если её нет
            project_root = os.path.abspath(
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
            )
            base_logs_dir = os.path.join(project_root, "logs", "game")

            try:
                os.makedirs(base_logs_dir, exist_ok=True)
            except (OSError, PermissionError):
                base_logs_dir = os.path.join(os.getcwd(), "logs", "game")
                os.makedirs(base_logs_dir, exist_ok=True)

            # Очищаем старые логи при первом запуске
            if cls._instance_counter == 1:
                cls._cleanup_old_logs(base_logs_dir)

            # Создаем папку с полной датой для текущей сессии
            import re
            from datetime import datetime

            base_date_folder = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            logs_dir = os.path.join(base_logs_dir, base_date_folder)

            if os.path.exists(logs_dir):
                pattern = re.compile(
                    r"^" + re.escape(base_date_folder) + r"_(\d{4})$"
                )
                max_number = 0
                try:
                    for item in os.listdir(base_logs_dir):
                        item_path = os.path.join(base_logs_dir, item)
                        if os.path.isdir(item_path):
                            match = pattern.match(item)
                            if match:
                                number = int(match.group(1))
                                max_number = max(max_number, number)
                except Exception:
                    pass

                date_folder = f"{base_date_folder}_{max_number + 1:04d}"
                logs_dir = os.path.join(base_logs_dir, date_folder)

            try:
                os.makedirs(logs_dir, exist_ok=True)
            except (OSError, PermissionError):
                logs_dir = base_logs_dir

            # Создаем ротирующий файловый handler для асинхронного логгера
            # Это НЕ блокирует основной поток — записи обрабатываются в отдельном потоке!
            base_log_file = os.path.join(logs_dir, "ai_player.log")
            file_handler = RotatingLinesFileHandler(
                base_log_file,
                max_lines=5000,
                encoding="utf-8",
            )
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
            file_handler.setFormatter(formatter)

            # Получаем уровень логирования из централизованной конфигурации
            log_level = get_log_level()

            # Создаем очередь ПЕРЕД созданием QueueListener (критично для избежания race condition)
            async_logger.log_queue = queue.Queue(-1)

            # Настраиваем асинхронное логирование с QueueHandler + QueueListener (P0.5.1)
            queue_listener = logging.handlers.QueueListener(
                async_logger.log_queue,
                file_handler,
                respect_handler_level=True,
            )
            async_logger.setup_async_logging(
                file_handler=file_handler,
                log_level=log_level,
                logger=logger,
                queue_listener=queue_listener,
            )

            # StreamHandler для онлайн-вывода в консоль (только ERROR)
            import sys

            console_handler = logging.StreamHandler(sys.stderr)
            console_handler.setLevel(logging.ERROR)
            console_handler.setFormatter(
                logging.Formatter(
                    "%(asctime)s - %(levelname)s - %(message)s",
                    datefmt="%H:%M:%S",
                )
            )
            console_handler._is_console_handler = True

            # Добавляем handlers к логгеру.
            # file_handler НЕ добавляем напрямую: он принадлежит QueueListener
            # и вызывается в отдельном потоке. Прямое добавление приводило к
            # синхронной записи в основной поток и дублированию строк в файле.
            logger.addHandler(console_handler)

            logger.propagate = False

        # Устанавливаем уровень логирования для этого экземпляра и handler
        log_level = get_log_level()
        logger.setLevel(logging.DEBUG)

        for handler in logger.handlers:
            if hasattr(handler, "_is_console_handler"):
                continue
            else:
                handler.setLevel(logging.DEBUG)

        root_logger = logging.getLogger()
        if root_logger.level > log_level:
            root_logger.setLevel(log_level)
        for root_handler in root_logger.handlers:
            if hasattr(root_handler, "_is_console_handler"):
                continue
            if root_handler.level > log_level:
                root_handler.setLevel(log_level)

        # Перенаправляем bounce_debug/trajectory_debug в файловый handler
        for _debug_name in (
            "bounce_debug",
            "trajectory_debug",
            "reaction_debug",
            "magic_offset_debug",
            "trajectory_sim",
        ):
            _dl = logging.getLogger(_debug_name)
            _dl.handlers.clear()
            for _dh in logger.handlers:
                if not hasattr(_dh, "_is_console_handler"):
                    _dl.addHandler(_dh)
            _dl.setLevel(logging.DEBUG)
            _dl.propagate = False

        # Логируем установленный уровень для диагностики (только один раз при создании)
        logger.info(
            f"[LOGGING CONFIG] Уровень логирования: {logging.getLevelName(log_level)}, "
            f"async_logger._is_setup={async_logger.is_setup()}, "
            f"queue_handler exists={async_logger.queue_handler is not None}, "
            f"log_queue exists={async_logger.log_queue is not None}"
        )

        return logger
