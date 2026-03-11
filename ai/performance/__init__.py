"""
Модуль для логирования производительности AI системы и аналитики

Содержит:
- PerformanceLogger: класс для логирования действий AI
- PerformanceAnalytics: класс для аналитики и отчетности
- Вспомогательные функции и утилиты
"""

from .logging_core import (
    PerformanceLogger,
    get_ai_directory,
    CustomJSONEncoder,
)

from .logging_analytics import (
    PerformanceAnalytics,
    generate_performance_report_static,
    analyze_trends_static,
)

__all__ = [
    "PerformanceLogger",
    "PerformanceAnalytics",
    "get_ai_directory",
    "CustomJSONEncoder",
    "generate_performance_report_static",
    "analyze_trends_static",
]
