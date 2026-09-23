"""
Статистические методы ReactionTimeTracker.
"""

import logging
import statistics
from typing import List

from game.game_config import BALL_SPEED_MAX

from .reaction_metrics_models import (
    HUMAN_REACTION_TIME_AVG_MS,
    HUMAN_REACTION_TIME_MIN_MS,
    HUMAN_REACTION_TIME_MAX_MS,
    ReactionEvent,
    ReactionMetrics,
)


def calculate_metrics(events: List[ReactionEvent]) -> ReactionMetrics:
    metrics = ReactionMetrics()

    if not events:
        return metrics

    reaction_times = [
        e.reaction_time_ms for e in events if e.reaction_time_ms > 0
    ]

    if reaction_times:
        metrics.total_events = len(events)
        metrics.avg_reaction_time_ms = statistics.mean(reaction_times)
        metrics.min_reaction_time_ms = min(reaction_times)
        metrics.max_reaction_time_ms = max(reaction_times)

        if len(reaction_times) > 1:
            metrics.std_reaction_time_ms = statistics.stdev(reaction_times)
        else:
            metrics.std_reaction_time_ms = 0.0
    else:
        metrics.total_events = len(events)
        metrics.avg_reaction_time_ms = 0.0
        metrics.min_reaction_time_ms = 0.0
        metrics.max_reaction_time_ms = 0.0
        metrics.std_reaction_time_ms = 0.0

    ball_speeds = [min(e.ball_speed, BALL_SPEED_MAX) for e in events]
    if ball_speeds:
        metrics.avg_ball_speed = statistics.mean(ball_speeds)

    successful = sum(1 for e in events if e.successful_intercept is True)
    total = sum(1 for e in events if e.successful_intercept is not None)

    logger = logging.getLogger("reaction_debug")

    logger.debug(f"[CALC] events count = {len(events)}")
    logger.debug(f"[CALC] total processed events = {total}")
    logger.debug(f"[CALC] successful count = {successful}")

    if total > 0:
        metrics.intercept_success_rate = successful / total
        logger.debug(
            f"[CALC] intercept_success_rate = "
            f"{metrics.intercept_success_rate:.1%}"
        )
    else:
        metrics.intercept_success_rate = 0.0
        logger.debug(f"[CALC] NO processed events!")

    time_to_intercept_list = [
        e.time_to_intercept for e in events if e.time_to_intercept > 0
    ]
    if time_to_intercept_list:
        metrics.avg_time_to_intercept = statistics.mean(
            time_to_intercept_list
        )

    metrics.reaction_score = _calculate_reaction_score(metrics)
    metrics.relative_performance = _calculate_relative_performance(metrics)
    metrics.performance_grade = _get_performance_grade(metrics)

    return metrics


def _calculate_reaction_score(metrics: ReactionMetrics) -> float:
    if not metrics.events:
        return 0.0

    score = 100.0

    avg_reaction = metrics.avg_reaction_time_ms
    if avg_reaction > 0:
        speed_factor = max(1.0, metrics.avg_ball_speed / 10.0)
        ideal_reaction = HUMAN_REACTION_TIME_AVG_MS / speed_factor

        if avg_reaction > ideal_reaction:
            penalty = (
                (avg_reaction - ideal_reaction) / ideal_reaction
            ) * 30
            score -= min(penalty, 30.0)

    failure_rate = 1.0 - metrics.intercept_success_rate
    score -= failure_rate * 40

    if metrics.std_reaction_time_ms > 50:
        variance_penalty = (
            (metrics.std_reaction_time_ms - 50) / 50 * 10
        )
        score -= min(variance_penalty, 10.0)

    return max(0.0, min(100.0, score))


def _calculate_relative_performance(metrics: ReactionMetrics) -> float:
    if metrics.avg_reaction_time_ms <= 0:
        return 0.0

    relative = (
        HUMAN_REACTION_TIME_AVG_MS / metrics.avg_reaction_time_ms
    )
    return relative


def _get_performance_grade(metrics: ReactionMetrics) -> str:
    score = metrics.reaction_score

    if score >= 90:
        return "Отлично"
    elif score >= 70:
        return "Хорошо"
    elif score >= 50:
        return "Удовлетворительно"
    else:
        return "Плохо"


def print_summary(metrics: ReactionMetrics) -> None:
    if metrics.total_events == 0 and metrics.events:
        metrics = calculate_metrics(metrics.events)

    print("\n" + "=" * 60)
    print("           ОЦЕНКА ВРЕМЕНИ РЕАКЦИИ ПЛАТФОРМЫ")
    print("=" * 60)

    if not metrics.events and metrics.total_events == 0:
        print("\n  Нет данных о реакции платформы.")
        print("=" * 60 + "\n")
        return

    print(f"\n  [СТАТИСТИКА]")
    print(f"  Всего событий реакции:    {metrics.total_events}")
    print(
        f"  Успешных перехватов:    "
        f"{metrics.intercept_success_rate:.1%}"
    )

    print(f"\n  [ВРЕМЯ РЕАКЦИИ]")
    print(
        f"  Среднее время реакции:    "
        f"{metrics.avg_reaction_time_ms:.4f} мс"
    )
    print(
        f"  Минимальное время:       "
        f"{metrics.min_reaction_time_ms:.4f} мс"
    )
    print(
        f"  Максимальное время:      "
        f"{metrics.max_reaction_time_ms:.4f} мс"
    )
    print(
        f"  Стандартное отклонение: "
        f"{metrics.std_reaction_time_ms:.4f} мс"
    )

    print(f"\n  [СКОРОСТЬ МЯЧА]")
    print(f"  Средняя скорость:        {metrics.avg_ball_speed:.1f}")

    print(f"\n  [СРАВНЕНИЕ С ЧЕЛОВЕКОМ]")
    print(f"  Эталон мин. (спортсмен): {HUMAN_REACTION_TIME_MIN_MS} мс")
    print(f"  Эталон средний:          {HUMAN_REACTION_TIME_AVG_MS} мс")
    print(f"  Эталон макс.:            {HUMAN_REACTION_TIME_MAX_MS} мс")
    print(
        f"  Относительная произв.:   "
        f"{metrics.relative_performance:.2f}x"
    )

    relative = metrics.relative_performance
    if relative >= 1.0:
        comparison = "быстрее человека"
    elif relative >= 0.7:
        comparison = "как человек"
    else:
        comparison = "медленнее человека"
    print(f"  Сравнение:               {comparison}")

    print(f"\n  [ИТОГОВАЯ ОЦЕНКА]")
    print(
        f"  Комплексная оценка:      "
        f"{metrics.reaction_score:.0f}/100"
    )
    print(f"  Оценка:                  {metrics.performance_grade}")

    print("\n" + "=" * 60 + "\n")
