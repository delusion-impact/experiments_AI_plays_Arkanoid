"""
Асинхронный обработчик логирования с использованием QueueHandler и QueueListener.

Этот модуль предоставляет настройку логирования в отдельном потоке,
что предотвращает блокировку основного игрового цикла при записи логов.

УСТАРЕЛО: Используйте ai.utils.loggers.AsyncLogger или utils.logging.AsyncLogger
"""

# Реэкспорт из нового модуля для обратной совместимости
from ai.utils.loggers import AsyncLogger
from ai.utils.loggers import __all__ as _utils_all
from ai.utils.loggers import get_async_logging_setup, stop_async_logging


# Устаревший класс для обратной совместимости
class AsyncLoggingSetup(AsyncLogger):
    """
    Устаревший класс настройки асинхронного логирования.

    Используйте ai.utils.loggers.AsyncLogger
    """



# Обновляем __all__ для обратной совместимости
__all__ = _utils_all + [
    "AsyncLoggingSetup",
    "get_async_logging_setup",
    "stop_async_logging",
]
