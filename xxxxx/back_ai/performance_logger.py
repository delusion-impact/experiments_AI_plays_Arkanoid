"""
Модуль для логирования производительности AI системы.

Этот файл служит фасадом для обратной совместимости.
Основная функциональность перенесена в ai.utils.loggers и ai/utils/loggers.py
"""

# Реэкспорт из нового модуля
from ai.utils.loggers import PerformanceLogger
from ai.utils.loggers import _CustomJSONEncoder as CustomJSONEncoder
from ai.utils.loggers import _get_ai_directory as get_ai_directory

__all__ = ["PerformanceLogger", "get_ai_directory", "CustomJSONEncoder"]
