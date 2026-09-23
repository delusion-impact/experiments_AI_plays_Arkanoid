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

    Ключевая особенность (P0.5.1 FIX): если передан готовый QueueListener через
    параметр queue_listener, он используется как есть без пересоздания,
    что позволяет корректно передавать уровень логирования и избежать проблем
    с наследованием уровня DEBUG по умолчанию от root logger.
    """

    def __init__(self):
        self.log_queue: Optional[queue.Queue] = None
        self.queue_handler: Optional[logging.handlers.QueueHandler] = None
        self._listener_provided: bool = False  # Флаг что listener был передан извне
        self._is_setup: bool = False

    def setup_async_logging(
        self,
        file_handler: logging.Handler,
        log_level: int = logging.INFO,
        logger: Optional[logging.Logger] = None,
        queue_listener: Optional[logging.handlers.QueueListener] = None,
    ) -> logging.Logger:
        """Настраивает асинхронное логирование через QueueHandler.

        Ключевой момент P0.5.1 FIX: если передан queue_listener, он используется как есть.
        Это позволяет корректно передавать уровень логирования и избежать проблем
        с наследованием уровня DEBUG по умолчанию от root logger.

        Args:
            file_handler: Файловый handler для записи логов.
            log_level: Уровень логирования (DEBUG/INFO/WARNING).
            logger: Целевой логгер, который получает queue handler.
            queue_listener: Опционально — если передан готовый QueueListener, он используется как есть.

        Returns:
            Целевой логгер с подключенным async handler-ом.
        """
        if self._is_setup and logger is None:
            return logging.getLogger()

        # Если уже настроено и не дано новый listener — возвращаем текущий
        if self._is_setup and queue_listener is None:
            return logger or logging.getLogger()

        # Создаем очередь
        self.log_queue = queue.Queue(-1)

        # Если передан готовый listener — останавливаем старый если есть
        old_listener = getattr(self, '_provided_listener', None)
        if old_listener is not None and old_listener.is_alive():
            old_listener.stop()

        # Если передан готовый listener — используем его как есть
        if queue_listener is not None:
            self._listener_provided = True
            # Создаём свой QueueHandler с той же очередью (он будет писать в тот же файл)
            self.queue_handler = logging.handlers.QueueHandler(self.log_queue)

        else:
            # Сбрасываем level перед установкой (чтобы не наследовался DEBUG по умолчанию)
            if self.queue_handler is not None:
                self.queue_handler.setLevel(logging.NOTSET)

            self.queue_handler = logging.handlers.QueueHandler(self.log_queue)
            self.queue_handler.setLevel(log_level)

            self.queue_listener = logging.handlers.QueueListener(
                self.log_queue, file_handler, respect_handler_level=True
            )

        if hasattr(queue_listener, 'start'):
            queue_listener.start()

        # _listener_provided = True только если listener был передан как параметр (не создан внутри)
        self._is_setup = True

        target_logger = logger or logging.getLogger()
        target_logger.setLevel(log_level)

        target_logger.addHandler(self.queue_handler)

        return target_logger

    def stop(self) -> None:
        """Останавливает асинхронный логгер.

        Останавливает listener, очищает очередь и сбрасывает флаг.
        
        Важно: останавливает listener даже если он был передан извне через параметр
        queue_listener в setup_async_logging().
        """
        # Если listener был предоставлен извне — останавливаем его
        if self._is_setup and self._listener_provided:
            provided = getattr(self, '_provided_listener', None)
            if provided is not None and hasattr(provided, 'stop'):
                provided.stop()

        # Полная очистка состояния
        if self.queue_handler is not None:
            self.queue_handler = None

        if self.log_queue is not None:
            try:
                while True:
                    self.log_queue.get_nowait()
            except queue.Empty:
                pass
            self.log_queue = None

        # Очищаем listener атрибут если он был сохранён
        if hasattr(self, '_provided_listener'):
            delattr(self, '_provided_listener')

        self._is_setup = False

    def get_queue(self) -> queue.Queue:
        """Возвращает очередь для асинхронного логгера."""
        return self.log_queue

    def get_queue_handler(self) -> logging.handlers.QueueHandler:
        """Возвращает QueueHandler, если он был создан."""
        if not self._is_setup or not self.queue_handler:
            raise RuntimeError("setup_async_logging() must be called first")
        return self.queue_handler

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
    """Получает глобальную инстанцию асинхронного логгера.
    
    Returns:
        Экземпляр AsyncLogger
    """
    global _async_logging_setup
    if _async_logging_setup is None:
        _async_logging_setup = AsyncLogger()
    return _async_logging_setup


def stop_async_logging() -> None:
    """Останавливает глобальный асинхронный логгер.

    Полностью останавливает и сбрасывает глобальную инстанцию AsyncLogger,
    чтобы избежать состояния когда listener остановлен но _is_setup остаётся True.
    
    Это позволяет после stop_async_logging() корректно перезапустить через setup_async_logging().
    """
    global _async_logging_setup
    if _async_logging_setup is not None:
        # Если listener был предоставлен извне — останавливаем его
        if _async_logging_setup._is_setup and _async_logging_setup._listener_provided:
            provided = getattr(_async_logging_setup, '_provided_listener', None)
            if provided is not None and hasattr(provided, 'stop'):
                provided.stop()

        # Полная очистка состояния
        if _async_logging_setup.queue_handler is not None:
            _async_logging_setup.queue_handler = None

        if _async_logging_setup.log_queue is not None:
            try:
                while True:
                    _async_logging_setup.log_queue.get_nowait()
            except queue.Empty:
                pass
            _async_logging_setup.log_queue = None

        # Очищаем listener атрибут если он был сохранён
        if hasattr(_async_logging_setup, '_provided_listener'):
            delattr(_async_logging_setup, '_provided_listener')

        _async_logging_setup._is_setup = False
        _async_logging_setup = None


if __name__ == "__main__":
    import logging

    async_logger = get_async_logging_setup()
    logger = logging.getLogger("test")
    file_handler = logging.FileHandler("test_stop.log", encoding="utf-8")

    queue_listener = logging.handlers.QueueListener(
        async_logger.log_queue if hasattr(async_logger, "log_queue") else __import__("queue").Queue(),
        file_handler, respect_handler_level=True
    )

    async_logger.setup_async_logging(
        file_handler=file_handler, log_level=logging.INFO, logger=logger, queue_listener=queue_listener
    )
    print("Setup complete, _is_setup =", async_logger._is_setup)

    stop_async_logging()
    print("After stop(), global _async_logging_setup is None:", _async_logging_setup is None)
