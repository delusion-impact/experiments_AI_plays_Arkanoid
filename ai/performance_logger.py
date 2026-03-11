"""
Модуль для логирования производительности AI системы.

Этот файл служит фасадом для обратной совместимости.
Основная функциональность перенесена в utils.logging и ai/utils/loggers.py
"""

# Реэкспорт из нового модуля
from utils.logging import (
    PerformanceLogger,
    get_ai_directory,
    CustomJSONEncoder,
    ReactionEvent,
    ReactionMetrics,
    ReactionTimeTracker,
    PerformanceAnalyzer,
    calculate_performance_score,
    get_performance_grade,
    compare_to_human,
    create_reaction_time_tracker,
    __all__ as _utils_all,
)

__all__ = _utils_all
