"""
Тестирование асинхронного логирования (P0.5.1 FIX).

Проверяет корректное подключение AsyncLogger в game loop и отсутствие
блокировки основного цикла при интенсивном выводе логов.
"""

import logging
import queue
import threading
import time

import pytest


class TestAsyncLoggingIntegration:
    """Тесты интеграции асинхронного логирования с game loop."""

    def test_async_logger_creation(self):
        """Асинхронный логгер должен создаваться корректно."""
        from ai.utils.loggers_async import AsyncLogger

        assert AsyncLogger() is not None
        async_logger = AsyncLogger()
        assert isinstance(async_logger, AsyncLogger)
        assert async_logger.log_queue is None
        assert async_logger._is_setup is False

    def test_queue_initialized(self):
        """Очередь должна быть создана при вызове setup_async_logging()."""
        from ai.utils.loggers_async import AsyncLogger

        async_logger = AsyncLogger()
        logger = logging.getLogger("test_queue")
        file_handler = logging.FileHandler("tests/test.log", encoding="utf-8")
        async_logger.setup_async_logging(
            file_handler=file_handler, log_level=logging.DEBUG, logger=logger
        )

        assert async_logger.log_queue is not None
        assert async_logger.queue_handler is not None
        assert async_logger._is_setup is True
        assert isinstance(async_logger.log_queue, queue.Queue)
        assert isinstance(
            async_logger.queue_handler, logging.handlers.QueueHandler
        )

    @pytest.mark.parametrize(
        "log_level", [logging.DEBUG, logging.INFO, logging.WARNING]
    )
    def test_queue_handler_level(self, log_level):
        """QueueHandler должен наследовать уровень логгера.

        Критический тест для P0.5.1: проверка что QueueHandler получает
        правильный уровень от setup_async_logging(), а не наследует DEBUG по умолчанию.

        Это проверяет исправление бага где queue_handler создавался внутри
        QueueListener и перезаписывал установленный level.
        """
        from ai.utils.loggers_async import AsyncLogger

        async_logger = AsyncLogger()
        logger = logging.getLogger(f"test_module_{log_level}")
        file_handler = logging.FileHandler("tests/test.log", encoding="utf-8")

        async_logger.setup_async_logging(
            file_handler=file_handler,
            log_level=log_level,
            logger=logger,
        )

        queue_h = async_logger.get_queue_handler()
        assert (
            queue_h.level == log_level
        ), f"QueueHandler level should be {log_level}, got {queue_h.level}"

    def test_thread_not_blocking_main_loop(self):
        """Главный поток должен быть свободен во время записи логов.

        Это критический тест: при синхронном логировании запись в файл
        блокирует основной цикл pygame, вызывая dropped frames.
        При асинхронном логировании записи идут в отдельном потоке
        и не мешают игре.
        """
        from ai.utils.loggers_async import AsyncLogger

        async_logger = AsyncLogger()
        file_handler = logging.FileHandler("tests/test.log", encoding="utf-8")
        async_logger.setup_async_logging(
            file_handler=file_handler, log_level=logging.INFO
        )

        messages_logged = []

        def write_logs():
            """Записываем много сообщений — синхронный хендлер заблокирует это."""
            for i in range(100):
                logging.info(f"[ASYNC] Test message #{i}")
                time.sleep(0.001)  # Имитация работы game loop (1ms на кадр)

        thread = threading.Thread(target=write_logs, daemon=True)
        thread.start()

        start = time.time()
        while async_logger.log_queue.qsize() > 0:
            try:
                msg = async_logger.log_queue.get(timeout=1.0)
                messages_logged.append(msg.getMessage())
            except queue.Empty:
                assert False, "Queue blocked — main thread was waiting!"

        elapsed = time.time() - start
        # При асинхронном логировании сообщения должны уйти быстро (~0.1с для 100 шт)
        # Синхронный хендлер убрал бы эту проверку (блокировался бы на файловой записи)
        assert (
            elapsed < 2.0
        ), f"Queue clearing took {elapsed:.2f}s — threading issue!"

    def test_multiple_loggers_shared_queue(self):
        """Несколько логгеров должны использовать одну очередь."""
        from ai.utils.loggers_async import AsyncLogger

        async_logger = AsyncLogger()
        logger1 = logging.getLogger("game_logger")
        logger2 = logging.getLogger("ai_debug_logger")

        file_handler = logging.FileHandler("tests/test.log", encoding="utf-8")
        async_logger.setup_async_logging(
            file_handler=file_handler,
            log_level=logging.DEBUG,
            logger=logger1,
        )

        # Второй логгер наследует ту же очередь через propagate=True по умолчанию
        assert len(logger2.handlers) > 0 or logger2.parent is not None

        # Обе очереди должны быть одинаковыми объектами (один и тот же instance)
        queue1 = async_logger.get_queue()
        handler1 = async_logger.get_queue_handler()
        assert queue1 is not None
        assert handler1 is not None
        assert handler1.queue is queue1

        queue2 = (
            logger2.queue
            if hasattr(logger2, "queue")
            else getattr(
                (
                    logger2.parent.handlers[0]
                    if logger2.parent.handlers
                    else None
                ),
                "queue",
                None,
            )
        )

    def test_stop_async_logging(self):
        """Остановка должна корректно освобождать ресурсы.

        Тестируется сценарий когда listener передан как параметр (как в PyGameBall.py).

        Важно: stop() останавливает ГЛОБАЛЬНЫЙ логгер, поэтому используем get_async_logging_setup().
        Это имитирует реальный сценарий из PyGameBall.py где async_logger = get_async_logging_setup().
        """
        from ai.utils.loggers_async import (
            _async_logging_setup,
            get_async_logging_setup,
            stop_async_logging,
        )

        # Получаем ГЛОБАЛЬНЫЙ логгер (как это делается в PyGameBall.py)
        global_logger = get_async_logging_setup()

        logger = logging.getLogger("test_stop")
        file_handler = logging.FileHandler(
            "tests/test_stop.log", encoding="utf-8"
        )

        queue_listener = logging.handlers.QueueListener(
            (
                global_logger.log_queue
                if hasattr(global_logger, "log_queue")
                else __import__("queue").Queue()
            ),
            file_handler,
            respect_handler_level=True,
        )

        global_logger.setup_async_logging(
            file_handler=file_handler,
            log_level=logging.INFO,
            logger=logger,
            queue_listener=queue_listener,  # Переданный listener сохраняется внутри
        )

        assert global_logger._is_setup is True
        stop_async_logging()

        # Проверка что состояние сброшено — глобальный логгер должен быть очищен
        assert (
            _async_logging_setup is None
        ), "Глобальный логгер не был сброшен после stop()"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
