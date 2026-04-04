"""
Модуль для логирования производительности AI системы и аналитики

Содержит:
- PerformanceLogger: класс для логирования действий AI
- PerformanceAnalytics: класс для аналитики и отчетности
- Вспомогательные функции и утилиты
"""

from .logging_analytics import (PerformanceAnalytics, analyze_trends_static,
                                generate_performance_report_static)
from .logging_core import (CustomJSONEncoder, PerformanceLogger,
                           get_ai_directory)

__all__ = [
    "PerformanceLogger",
    "PerformanceAnalytics",
    "get_ai_directory",
    "CustomJSONEncoder",
    "generate_performance_report_static",
    "analyze_trends_static",
]
