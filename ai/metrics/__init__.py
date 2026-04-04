"""
Пакет метрик для оценки производительности AI.

Содержит модули для:
- reaction_metrics: отслеживание времени реакции платформы
- performance_metrics: интеграция с игровым состоянием и анализ производительности
"""

from ai.metrics.performance_metrics import (SEPARATION_ZONE_BOTTOM_DEFAULT,
                                            SEPARATION_ZONE_TOP_DEFAULT,
                                            PerformanceAnalyzer,
                                            calculate_performance_score,
                                            compare_to_human,
                                            get_performance_grade,
                                            integrate_with_game_state)
from ai.metrics.reaction_metrics import (DEFAULT_FPS,
                                         HUMAN_REACTION_TIME_AVG_MS,
                                         HUMAN_REACTION_TIME_MAX_MS,
                                         HUMAN_REACTION_TIME_MIN_MS,
                                         ReactionEvent, ReactionMetrics,
                                         ReactionTimeTracker,
                                         create_reaction_time_tracker)

__all__ = [
    # Reaction metrics
    "ReactionEvent",
    "ReactionMetrics",
    "ReactionTimeTracker",
    "create_reaction_time_tracker",
    "HUMAN_REACTION_TIME_MIN_MS",
    "HUMAN_REACTION_TIME_AVG_MS",
    "HUMAN_REACTION_TIME_MAX_MS",
    "DEFAULT_FPS",
    # Performance metrics
    "integrate_with_game_state",
    "calculate_performance_score",
    "get_performance_grade",
    "compare_to_human",
    "PerformanceAnalyzer",
    "SEPARATION_ZONE_TOP_DEFAULT",
    "SEPARATION_ZONE_BOTTOM_DEFAULT",
]
