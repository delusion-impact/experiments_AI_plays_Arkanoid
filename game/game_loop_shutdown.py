# -*- coding: utf-8 -*-
"""Финальная обработка при выходе из игры"""

import sys
from typing import Any

import pygame  # type: ignore[reportMissingImports]

from game.game_loop_initialization import save_training_data_on_exit


def finalize_game_exit(
    training_mode: bool,
    ai_player: Any,
    training_rounds: int,
    logger: Any,
    freeze_monitor: Any,
) -> None:
    """Финальная обработка при выходе из игры"""
    save_training_data_on_exit(
        training_mode,
        ai_player,
        training_rounds,
        logger,
    )

    if training_mode and ai_player is not None:
        if hasattr(ai_player, "reaction_time_tracker"):
            ai_player.reaction_time_tracker.print_total_summary()

    freeze_stats = freeze_monitor.get_stats()
    logger.info(
        f"[FREEZE_MONITOR] Финальная статистика: "
        f"Avg={freeze_stats['avg_frame_time_ms']:.1f}ms, "
        f"Max={freeze_stats['max_frame_time_ms']:.1f}ms, "
        f"Freezes={freeze_stats['freeze_count']}, "
        f"Critical={freeze_stats['critical_freeze_count']}"
    )

    pygame.quit()
    sys.exit(0)
