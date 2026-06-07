"""
Асинхронное логирование для AI системы.

Содержит классы AsyncLogger, _CustomJSONEncoder, BufferedLogger,
BufferedLoggerAdapter и вспомогательные функции.
"""

import json
import logging
import logging.handlers
import os
import queue
import sys
import threading
from typing import Any, Optional

from ..platform_utils import _extract_bundled_ai_files


class AsyncLogger:
    """
    Обёртка для всех async логирования.

    Использует QueueHandler и QueueListener для записи логов в отдельном потоке,
    что предотвращает блокировку основного игрового цикла.
    """

    def __init__(self):
        self.log_queue: Optional[queue.Queue] = None
        self.queue_handler: Optional[logging.handlers.QueueHandler] = None
        self.queue_listener: Optional[logging.handlers.QueueListener] = None
        self._listener_thread: Optional[threading.Thread] = None
        self._is_setup: bool = False

    def setup_async_logging(
        self,
        file_handler: logging.Handler,
        log_level: int = logging.INFO,
        logger: Optional[logging.Logger] = None,
    ) -> logging.Logger:
        if self._is_setup:
            return logger or logging.getLogger()

        self.log_queue = queue.Queue(-1)

        self.queue_handler = logging.handlers.QueueHandler(self.log_queue)
        self.queue_handler.setLevel(log_level)

        self.queue_listener = logging.handlers.QueueListener(
            self.log_queue, file_handler, respect_handler_level=True
        )

        self.queue_listener.start()
        self._is_setup = True

        target_logger = logger or logging.getLogger()
        target_logger.setLevel(log_level)

        target_logger.addHandler(self.queue_handler)

        return target_logger

    def stop(self) -> None:
        if self.queue_listener:
            self.queue_listener.stop()
            self.queue_listener = None

        if self.queue_handler:
            self.queue_handler = None

        if self.log_queue:
            try:
                while True:
                    self.log_queue.get_nowait()
            except queue.Empty:
                pass
            self.log_queue = None

        self._is_setup = False

    def is_setup(self) -> bool:
        return self._is_setup


def _get_ai_directory() -> str:
    """Определяет каталог для AI файлов (логи и модели)."""

    def is_frozen():
        return getattr(sys, "frozen", False)

    if not is_frozen():
        current_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
        ai_dir = os.path.join(current_dir, "ai")
        return ai_dir

    try:
        localappdata = os.environ.get("LOCALAPPDATA")
        if localappdata:
            game_dir = os.path.join(localappdata, "Games", "Arkanoid")
            ai_dir = os.path.join(game_dir, "ai")
            try:
                os.makedirs(ai_dir, exist_ok=True)
            except (OSError, PermissionError):
                pass
            _extract_bundled_ai_files(ai_dir)
            return ai_dir
    except (OSError, TypeError, ValueError):
        pass

    exe_dir = os.path.dirname(sys.executable)
    ai_dir = os.path.join(exe_dir, "ai")
    try:
        os.makedirs(ai_dir, exist_ok=True)
    except (OSError, PermissionError):
        pass
    _extract_bundled_ai_files(ai_dir)
    return ai_dir


class _CustomJSONEncoder(json.JSONEncoder):
    """Кастомный JSON encoder для сериализации Point и других объектов."""

    def default(self, obj: Any) -> Any:
        try:
            from ai.game_state import Point

            if isinstance(obj, Point):
                return {"x": obj.x, "y": obj.y}
        except ImportError:
            pass

        try:
            import pygame

            if isinstance(obj, pygame.Rect):
                return {
                    "x": obj.x,
                    "y": obj.y,
                    "width": obj.width,
                    "height": obj.height,
                    "centerx": obj.centerx,
                    "centery": obj.centery,
                }
        except ImportError:
            pass

        return super().default(obj)


class BufferedLogger(logging.Logger):
    """Заглушка для обратной совместимости"""

    pass


class BufferedLoggerAdapter(logging.LoggerAdapter):
    """Заглушка для обратной совместимости"""

    pass


_async_logging_setup: Optional[AsyncLogger] = None


def get_async_logging_setup() -> AsyncLogger:
    global _async_logging_setup
    if _async_logging_setup is None:
        _async_logging_setup = AsyncLogger()
    return _async_logging_setup


def stop_async_logging() -> None:
    global _async_logging_setup
    if _async_logging_setup:
        _async_logging_setup.stop()
        _async_logging_setup = None
