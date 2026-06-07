"""
Модуль для оценки времени реакции платформы.

Содержит метрики для оценки скорости реакции платформы (AI или человека)
с привязкой к скорости мяча. Позволяет сравнить производительность платформы
со скоростью реакции человека.

Основные метрики:
1. Reaction Time (время реакции) - время от момента входа мяча в зону
   разделения до начала движения платформы к целевой позиции.
2. Time to Intercept (время до перехвата) - время, которое есть у платформы
   для достижения точки перехвата мяча.
3. Reaction Score (оценка реакции) - комплексная оценка, учитывающая скорость
   мяча и время реакции.
4. Relative Performance (относительная производительность) - сравнение времени
   реакции платформы с эталонным временем реакции человека.
"""

from .reaction_metrics_models import (
    DEFAULT_FPS,
    HUMAN_REACTION_TIME_AVG_MS,
    HUMAN_REACTION_TIME_MAX_MS,
    HUMAN_REACTION_TIME_MIN_MS,
    ReactionEvent,
    ReactionMetrics,
)
from .reaction_metrics_tracker import (
    ReactionTimeTracker,
    create_reaction_time_tracker,
)

__all__ = [
    "DEFAULT_FPS",
    "HUMAN_REACTION_TIME_AVG_MS",
    "HUMAN_REACTION_TIME_MAX_MS",
    "HUMAN_REACTION_TIME_MIN_MS",
    "ReactionEvent",
    "ReactionMetrics",
    "ReactionTimeTracker",
    "create_reaction_time_tracker",
]
