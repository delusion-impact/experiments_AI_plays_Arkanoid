"""
Utils module for AI Arkanoid.
Contains logging, metrics, and utility functions.
"""

from utils.logging import (
    AsyncLogger,
    BufferedLogger,
    BufferedLoggerAdapter,
    PerformanceLogger,
    get_ai_directory,
    CustomJSONEncoder,
    ReactionEvent,
    ReactionMetrics,
    ReactionTimeTracker,
    create_reaction_time_tracker,
    PerformanceAnalyzer,
    calculate_performance_score,
    get_performance_grade,
    compare_to_human,
    HUMAN_REACTION_TIME_MIN_MS,
    HUMAN_REACTION_TIME_AVG_MS,
    HUMAN_REACTION_TIME_MAX_MS,
    DEFAULT_FPS,
)

# Новые модули
from utils.async_logging_handler import AsyncLogger as AsyncLoggerNew
from utils.buffered_logger_new import BufferedLogger as BufferedLoggerNew
from utils.performance_logger_new import PerformanceLogger as PerformanceLoggerNew
from utils.reaction_metrics_new import (
    ReactionTimeTracker as ReactionTimeTrackerNew,
    ReactionEvent as ReactionEventNew,
    ReactionMetrics as ReactionMetricsNew,
    create_reaction_time_tracker as create_reaction_time_tracker_new,
)

__all__ = [
    # Original
    "AsyncLogger",
    "BufferedLogger",
    "BufferedLoggerAdapter",
    "PerformanceLogger",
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
    # New modules
    "AsyncLoggerNew",
    "BufferedLoggerNew",
    "PerformanceLoggerNew",
    "ReactionTimeTrackerNew",
    "ReactionEventNew",
    "ReactionMetricsNew",
    "create_reaction_time_tracker_new",
]
