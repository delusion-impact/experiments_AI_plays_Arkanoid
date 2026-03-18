"""
Module: main_physics
Contains: process_ball_physics_and_collisions
"""

# Imports from original file
import random
import math
import sys
import time
from typing import Tuple, Optional, Any

try:
    from .game_config import (
        BALL_SIZE, BRICK_COLS, BRICK_ROWS, MAX_LIVES,
        PADDLE_SPEED, PADDLE_WIDTH, SCREEN_WIDTH,
        SEPARATION_ZONE_TOP, BALL_SPEED_MAX,
        RANDOM_BALL_START_DIRECTION,
    )
    from .game_models import Ball, Paddle
    from .game_utils import build_bricks
    from ai.ai_player import AIPlayer
except ImportError:
    from game.game_config import (
        BALL_SIZE, BRICK_COLS, BRICK_ROWS, MAX_LIVES,
        PADDLE_SPEED, PADDLE_WIDTH, SCREEN_WIDTH,
        SEPARATION_ZONE_TOP, BALL_SPEED_MAX,
        RANDOM_BALL_START_DIRECTION,
    )
    from game.game_models import Ball, Paddle
    from game.game_utils import build_bricks
    from ai.ai_player import AIPlayer

def process_ball_physics_and_collisions(

    ball: Ball,

    paddle: Paddle,

    bricks: list,

    score: int,

    lives_left: int,

    game_over: bool,

    game_started: bool,

    game_start_time: float,

    frame_counter: int,

    training_mode: bool,

    ai_player: Optional[AIPlayer],

    logger: Any,

    settings_manager: Any,

    training_rounds: int,

) -> Tuple[

    bool,

    Optional[Paddle],

    Optional[Ball],

    Optional[list],

    Optional[int],

    Optional[int],

    Optional[bool],

    Optional[bool],

    Optional[float],

    Optional[AIPlayer],

    Optional[int],

]:

    """

    Обрабатывает физику мяча и столкновения для одного кадра.

    В авторежиме не показывает экраны результатов - сразу перезапускает игру.



    Args:

        ball: Объект мяча

        paddle: Объект платформы

        bricks: Список кирпичей

        score: Текущий счет

        lives_left: Количество жизней

        game_over: Флаг окончания игры

        game_started: Флаг запуска игры

        game_start_time: Время начала игры

        frame_counter: Счетчик кадров

        training_mode: Режим обучения (всегда True)

        ai_player: Объект AI игрока

        logger: Логгер

        settings_manager: Менеджер настроек

        training_rounds: Количество раундов обучения



    Returns:

        Tuple: (should_exit, new_paddle, new_ball, new_bricks, new_score, new_lives_left, new_game_over, new_game_started, new_game_start_time, new_ai_player, new_training_rounds)

    """

    if not game_started:

        return False, None, None, None, None, None, None, None, None, None, None



    # Обновляем физику мяча используя модуль game_loop_physics

    _, should_continue = update_ball_physics(

        ball,

        paddle,

        frame_counter,

        game_started,

        training_mode,

        ai_player,

        logger,

    )

    if not should_continue:

        return False, None, None, None, None, None, None, None, None, None, None



    # Проверяем столкновения с платформой используя модуль game_loop_physics

    ball_hits_paddle_top, ball_hits_paddle_side, ball_stuck = check_paddle_collisions(

        ball,

        paddle,

        frame_counter,

        game_started,

        training_mode,

        ai_player,

        logger,

    )



    # Обрабатываем боковое столкновение используя модуль game_loop_physics

    if ball_hits_paddle_side:

        (

            should_continue,

            lives_left,

            game_over,

            new_paddle,

            new_ball,

            new_bricks,

            new_score,

            new_ai_player,

            new_game_start_time,

        ) = handle_paddle_side_collision(

            ball,

            paddle,

            lives_left,

            game_over,

            frame_counter,

            training_mode,

            ai_player,

            logger,

            bricks,

            score,

            game_start_time,

            settings_manager,

        )

        if new_paddle is not None:

            return (

                False,

                new_paddle,

                new_ball,

                new_bricks,

                new_score,

                lives_left,

                game_over,

                None,

                new_game_start_time,

                new_ai_player,

                None,

            )

        if not should_continue:

            return (

                False,

                None,

                None,

                None,

                None,

                lives_left,

                game_over,

                None,

                None,

                None,

                None,

            )



    # Обрабатываем прилипание мяча

    if ball_stuck:

        handle_ball_stuck(

            ball,

            paddle,

            frame_counter,

            game_started,

            training_mode,

            ai_player,

            logger,

        )

        return False, None, None, None, None, None, None, None, None, None, None



    # Обрабатываем отскок от верхней поверхности платформы

    if ball_hits_paddle_top:

        handle_paddle_top_bounce(

            ball,

            paddle,

            frame_counter,

            training_mode,

            ai_player,

            logger,

            bricks,

        )



    # Проверяем потерю мяча используя модуль game_loop_physics

    ball_lost, should_reset_ball = handle_ball_loss(

        ball,

        paddle,

        ball_hits_paddle_top,

        frame_counter,

        training_mode,

        ai_player,

        logger,

        bricks,

    )



    if ball_lost:

        # Мяч потерян - уменьшаем жизни

        lives_left -= 1

        # Вызываем on_ball_lost для регистрации и уменьшения скорости платформы

        if ai_player is not None:

            ai_player.on_ball_lost()

        # Вызываем callback реакции времени для метрик
        try:
            from ai.reaction_time_metrics import on_ball_lost_callback
            on_ball_lost_callback(
                ball_x=ball.rect.centerx,
                ball_y=ball.rect.centery,
                paddle_x=paddle.rect.centerx,
                paddle_y=paddle.rect.top,
            )
        except ImportError:
            pass

        # Уменьшаем скорость мяча при потере жизни (минимум 1)

        if ball.current_speed > 1:

            ball.decrease_speed()

            # Синхронизируем скорость мяча с AI

            if ai_player is not None and hasattr(ai_player, 'training_parameters'):

                ai_player.training_parameters['ball_speed'] = ball.current_speed

            if training_mode:

                logger.info(f"[SPEED REDUCTION] Скорость мяча уменьшена до {ball.get_speed()} при потере жизни")

        # КРИТИЧНО: Логируем после уменьшения жизней (только в файл, не в консоль)

        if training_mode:

            logger.info(

                f"[LIFE LOSS] Жизни уменьшены! lives_left={lives_left}, game_over={game_over}"

            )

        if should_reset_ball and lives_left > 0:

            ball.reset(paddle.rect)

            ball.vel_y = 0

            return (

                False,

                None,

                None,

                None,

                None,

                lives_left,

                False,

                None,

                None,

                None,

                None,

            )

        else:

            # Обрабатываем потерю всех жизней используя модуль game_loop_physics

            (

                should_continue,

                new_paddle,

                new_ball,

                new_bricks,

                new_score,

                new_lives_left,

                new_game_over,

                new_game_started,

                new_game_start_time,

                new_ai_player,

            ) = handle_all_lives_lost_after_ball_loss(

                ball,

                paddle,

                bricks,

                score,

                lives_left,

                game_start_time,

                frame_counter,

                training_mode,

                ai_player,

                logger,

                settings_manager,

            )

            if new_paddle is not None:

                return (

                    False,

                    new_paddle,

                    new_ball,

                    new_bricks,

                    new_score,

                    new_lives_left,

                    new_game_over,

                    new_game_started,

                    new_game_start_time,

                    new_ai_player,

                    None,

                )

            if not should_continue:

                return (

                    False,

                    None,

                    None,

                    None,

                    None,

                    new_lives_left,

                    new_game_over,

                    None,

                    None,

                    None,

                    None,

                )



            return (

                False,

                None,

                None,

                None,

                None,

                new_lives_left,

                new_game_over,

                None,

                None,

                None,

                None,

            )



    # Проверяем столкновения с кирпичами используя модуль game_loop_physics

    score_increase, _ = check_brick_collisions(

        ball,

        bricks,

        frame_counter,

        training_mode,

        ai_player,

        logger,

    )

    score += score_increase



    # Проверяем победу используя модуль game_loop_physics

    (

        should_exit,

        new_paddle,

        new_ball,

        new_bricks,

        new_score,

        new_lives_left,

        new_game_over,

        new_game_started,

        new_game_start_time,

        new_ai_player,

        new_training_rounds,

    ) = handle_victory_check(

        bricks,

        ball,

        paddle,

        score,

        lives_left,

        game_start_time,

        frame_counter,

        training_mode,

        ai_player,

        logger,

        settings_manager,

        training_rounds,

    )

    if should_exit:

        return True, None, None, None, None, None, None, None, None, None, None

    if new_paddle is not None:

        return (

            False,

            new_paddle,

            new_ball,

            new_bricks,

            new_score,

            new_lives_left,

            new_game_over,

            new_game_started,

            new_game_start_time,

            new_ai_player,

            new_training_rounds,

        )



    return (

        False,

        None,

        None,

        None,

        score,

        lives_left,

        game_over,

        game_started,

        None,

        None,

        None,

    )

