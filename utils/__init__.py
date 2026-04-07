"""
Utils module for AI Arkanoid.
Прокси-слой для обратной совместимости.
Все реальные классы находятся в ai.utils.loggers и ai.metrics.reaction_metrics
"""

# Импорт рабочих классов из актуальных модулей
from ai.utils.loggers import AsyncLogger, PerformanceLogger
from ai.metrics.reaction_metrics import (
    ReactionEvent,
    ReactionMetrics,
    ReactionTimeTracker,
    create_reaction_time_tracker,
    HUMAN_REACTION_TIME_MIN_MS,
    HUMAN_REACTION_TIME_AVG_MS,
    HUMAN_REACTION_TIME_MAX_MS,
)

# Заглушки для обратной совместимости
import logging
import json
import os
import sys


class BufferedLogger(logging.Logger):
    """Заглушка для обратной совместимости"""

    pass


class BufferedLoggerAdapter(logging.LoggerAdapter):
    """Заглушка для обратной совместимости"""

    pass


def get_ai_directory() -> str:
    """Прокси-функция для обратной совместимости"""
    if not getattr(sys, "frozen", False):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(current_dir, "ai")
    return os.path.join(os.path.dirname(sys.executable), "ai")


CustomJSONEncoder = json.JSONEncoder

DEFAULT_FPS = 60


# Прокси-функции для обратной совместимости
def get_async_logging_setup():
    from ai.utils.loggers import get_async_logging_setup

    return get_async_logging_setup()


def stop_async_logging():
    from ai.utils.loggers import stop_async_logging

    return stop_async_logging()


class PerformanceAnalyzer:
    """Заглушка - используй ReactionMetrics"""

    pass


def calculate_performance_score(*args, **kwargs):
    """Заглушка"""
    return 100.0


def get_performance_grade(*args, **kwargs):
    """Заглушка"""
    return "A"


def compare_to_human(*args, **kwargs):
    """Заглушка"""
    return True


__all__ = [
    "AsyncLogger",
    "BufferedLogger",
    "BufferedLoggerAdapter",
    "PerformanceLogger",
    "get_async_logging_setup",
    "stop_async_logging",
    "get_ai_directory",
    "CustomJSONEncoder",
    "ReactionEvent",
    "ReactionMetrics",
    "ReactionTimeTracker",
    "create_reaction_time_tracker",
    "PerformanceAnalyzer",
    "calculate_performance_score",
    "get_performance_grade",
    "compare_to_human",
    "HUMAN_REACTION_TIME_MIN_MS",
    "HUMAN_REACTION_TIME_AVG_MS",
    "HUMAN_REACTION_TIME_MAX_MS",
    "DEFAULT_FPS",
]
