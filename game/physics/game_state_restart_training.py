"""
Module: game_state_restart_training
Обработка результатов обучения AI при перезапуске игры.
"""

import sys
import threading
import time
from typing import Any, Optional

try:
    from ..game_config import MAX_LIVES
except ImportError:
    from game.game_config import MAX_LIVES


def _run_training_result_ai(
    ai_player: Any,
    ai_result: dict,
    is_victory: bool,
    score: int,
    game_time_seconds: int,
    training_mode: bool,
) -> None:
    try:
        ai_player.learn_from_result(ai_result)
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[GAME RESTART ERROR] learn_from_result: {e}")
    try:
        if hasattr(ai_player, "on_game_end"):
            ai_player.on_game_end(
                is_victory,
                score,
                game_time_seconds,
                training_mode=training_mode,
            )
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[GAME RESTART ERROR] on_game_end: {e}")


def update_perfect_win_counter(
    is_victory: bool,
    lives_left: int,
    logger: Any,
    ai_player: Optional[Any] = None,
) -> None:
    """Обновляет счетчик последовательных побед без потери жизней."""
    from game.game_config import BALL_SPEED_MAX
    from game.game_state_container import game_state

    if is_victory and lives_left == MAX_LIVES:
        game_state.game.perfect_win_counter += 1
        logger.info(f"[PERFECT WIN] {game_state.game.perfect_win_counter}")
    else:
        game_state.game.perfect_win_counter = 0

    if game_state.game.perfect_win_counter >= 6 and ai_player is not None:
        current_speed = (
            ai_player.get_optimal_ball_speed()
            if hasattr(ai_player, "get_optimal_ball_speed")
            else 0
        )
        if current_speed and current_speed < BALL_SPEED_MAX:
            new_speed = min(BALL_SPEED_MAX, current_speed + 1)
            if hasattr(ai_player, "training_parameters"):
                ai_player.training_parameters["ball_speed"] = new_speed
            logger.info(f"[SPEED RESTORE] {new_speed}")


def process_ai_training_result(
    ai_player: Any,
    is_victory: bool,
    bricks: list,
    score: int,
    game_start_time: float,
    lives_left: int,
    training_mode: bool,
) -> None:
    """Обрабатывает результат игры для обучения AI."""
    game_time_seconds = int(time.time() - game_start_time)
    total_bricks_in_level = score + len(bricks)
    total_bricks_destroyed = total_bricks_in_level - len(bricks)
    lives_lost = (
        MAX_LIVES - lives_left if not is_victory else MAX_LIVES - lives_left
    )

    ai_player.update_training_stats(
        total_bricks_destroyed,
        game_time_seconds,
        MAX_LIVES if not is_victory else lives_lost,
    )

    # Сохраняем реальное количество блоков ДО запуска треда (избегаем race
    # condition)
    ai_player._console_total_bricks_in_level = total_bricks_in_level

    ai_result = {
        "action_type": "game_end",
        "success": is_victory,
        "final_score": score,
        "game_duration": game_time_seconds,
        "bricks_remaining": len(bricks) if not is_victory else 0,
        "bricks_destroyed": total_bricks_destroyed,
        "lives_lost": MAX_LIVES if not is_victory else lives_lost,
    }

    threading.Thread(
        target=_run_training_result_ai,
        args=(
            ai_player,
            ai_result,
            is_victory,
            score,
            game_time_seconds,
            training_mode,
        ),
        daemon=True,
    ).start()


def handle_training_result(
    ai_player: Any,
    is_victory: bool,
    bricks: list,
    score: int,
    game_start_time: float,
    lives_left: int,
    training_mode: bool,
) -> None:
    """Обрабатывает результат обучения AI."""
    process_ai_training_result(
        ai_player,
        is_victory,
        bricks,
        score,
        game_start_time,
        lives_left,
        training_mode,
    )
