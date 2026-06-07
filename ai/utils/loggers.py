"""
Консолидированный модуль логирования для AI системы.
"""

from .loggers_async import (
    AsyncLogger,
    BufferedLogger,
    BufferedLoggerAdapter,
    get_async_logging_setup,
    stop_async_logging,
)
from .loggers_performance import PerformanceLogger

from ..metrics.reaction_metrics import (
    HUMAN_REACTION_TIME_AVG_MS,
    HUMAN_REACTION_TIME_MAX_MS,
    HUMAN_REACTION_TIME_MIN_MS,
    ReactionEvent,
    ReactionMetrics,
    ReactionTimeTracker,
    create_reaction_time_tracker,
)

DEFAULT_FPS = 60

__all__ = [
    "AsyncLogger",
    "PerformanceLogger",
    "get_async_logging_setup",
    "stop_async_logging",
    "ReactionEvent",
    "ReactionMetrics",
    "ReactionTimeTracker",
    "create_reaction_time_tracker",
    "BufferedLogger",
    "BufferedLoggerAdapter",
    "HUMAN_REACTION_TIME_MIN_MS",
    "HUMAN_REACTION_TIME_AVG_MS",
    "HUMAN_REACTION_TIME_MAX_MS",
    "DEFAULT_FPS",
]
