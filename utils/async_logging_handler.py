"""
Асинхронный обработчик логирования.
"""

import logging
import logging.handlers
import queue
import threading
from typing import Optional


class AsyncLogger:
    """
    Обёртка для асинхронного логирования с использованием QueueHandler и QueueListener.
    """

    def __init__(self):
        self.log_queue: Optional[queue.Queue] = None
        self.queue_handler: Optional[logging.handlers.QueueHandler] = None
        self.queue_listener: Optional[logging.handlers.QueueListener] = None
        self._listener_thread: Optional[threading.Thread] = None

    def setup_async_logging(
        self,
        file_handler: logging.Handler,
        log_level: int = logging.INFO,
        logger: Optional[logging.Logger] = None,
    ) -> logging.Logger:
        """Настраивает асинхронное логирование."""
        if self.queue_listener is not None:
            return logger or logging.getLogger()

        self.log_queue = queue.Queue(-1)
        self.queue_handler = logging.handlers.QueueHandler(self.log_queue)
        self.queue_handler.setLevel(log_level)

        self.queue_listener = logging.handlers.QueueListener(
            self.log_queue, file_handler, respect_handler_level=True
        )
        self.queue_listener.start()

        target_logger = logger or logging.getLogger()
        target_logger.setLevel(log_level)
        target_logger.addHandler(self.queue_handler)

        return target_logger

    def stop(self) -> None:
        """Останавливает асинхронное логирование."""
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
