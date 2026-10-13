"""
Main game loop extracted from PyGameBall.py.
"""

import pygame

from game.game_loop_ai import process_paddle_control
from game.game_loop_events import process_keyboard_events
from game.game_loop_physics import position_ball_on_paddle
from game.game_loop_physics_orchestrator import process_physics_and_ai
from game.game_loop_rendering import render_game_frame
from game.game_loop_shutdown import finalize_game_exit


def run_game_loop(
    screen,
    clock,
    font,
    big_font,
    settings_manager,
    score,
    lives_left,
    game_over,
    game_started,
    running,
    sound_enabled,
    training_mode,
    training_rounds,
    ai_player,
    paddle,
    ball,
    bricks,
    game_start_time,
    frame_counter,
    freeze_monitor,
    logger,
):
    while running:
        frame_counter += 1

        # P0.5.2 FIX: Убрали check_frame_time из основного цикла игры —
        # вызов в каждом кадре через асинхронный логгер блокировал игровой цикл.
        # Мониторинг теперь только для диагностики (вызывается вручную при
        # необходимости).

        if frame_counter <= 3:
            logger.debug(
                f"[AI DEBUG] Кадр {frame_counter}, "
                f"running={running}, game_started={game_started}"
            )

        events = pygame.event.get()
        running, exit_game, toggle_music, user_flag_undesirable = (
            process_keyboard_events(events)
        )

        if toggle_music:
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.stop()
            else:
                pygame.mixer.music.play(-1)

        if exit_game:
            pygame.quit()
            return

        if user_flag_undesirable:
            from game.game_loop_diagnostics import (
                process_user_flag_diagnostic,
            )

            process_user_flag_diagnostic(
                ai_player,
                ball,
                paddle,
                score,
                lives_left,
                bricks,
                frame_counter,
                logger,
            )

        if frame_counter <= 3:
            logger.debug(
                f"[AI DEBUG] После обработки событий, "
                f"game_started={game_started}, "
                f"game_over={game_over}, "
                f"training_mode={training_mode}"
            )

        position_ball_on_paddle(ball, paddle, game_started)

        if not game_over:
            if frame_counter <= 3:
                logger.debug(
                    "[AI DEBUG] В блоке if not game_over, "
                    "обновляем состояние игры"
                )

            (
                is_restart,
                should_exit,
                paddle,
                ball,
                bricks,
                score,
                lives_left,
                game_over,
                game_started,
                game_start_time,
                ai_player,
                training_rounds,
            ) = process_physics_and_ai(
                ball,
                paddle,
                bricks,
                score,
                lives_left,
                game_over,
                game_started,
                game_start_time,
                frame_counter,
                training_mode,
                ai_player,
                logger,
                settings_manager,
                training_rounds,
            )

            if is_restart:
                continue

            if should_exit:
                pygame.quit()
                return

            prev_paddle_cx = paddle.rect.centerx
            process_paddle_control(
                paddle,
                training_mode,
                ai_player,
                ball,
                frame_counter,
                logger,
            )
            paddle._velocity_x = paddle.rect.centerx - prev_paddle_cx

        render_game_frame(
            screen,
            ball,
            paddle,
            bricks,
            score,
            lives_left,
            font,
            big_font,
            clock,
            frame_counter,
            game_started,
            training_mode,
            training_rounds,
            ai_player,
            logger,
        )

        # log_freeze_stats вызывается на каждом кадре и блокирует цикл через асинхронный логгер.
        # Убираем для производительности — мониторинг работает только при
        # диагностике.

    finalize_game_exit(
        training_mode,
        ai_player,
        training_rounds,
        logger,
        freeze_monitor,
    )
