"""
Фасадный модуль физики/столкновений.

Ранее `game_loop_physics.py` содержал слишком много кода и был разбит на небольшие
модули (примерно по ~200 строк), но этот файл оставлен как совместимый фасад:
старые импорты продолжают работать.
"""

from typing import Tuple, Optional, Any

try:
    from .game_models import Ball, Paddle
    from ai.ai_player import AIPlayer
    from .game_config import BALL_SPEED_MIN
except ImportError:
    from game.game_models import Ball, Paddle
    from ai.ai_player import AIPlayer
    from game.game_config import BALL_SPEED_MIN

from .game_loop_physics_ball import update_ball_physics
from .game_loop_physics_paddle import (
    check_paddle_collisions,
    handle_paddle_top_bounce,
    handle_ball_stuck,
)
from .game_loop_physics_bricks import check_brick_collisions
from .game_loop_physics_loss import handle_ball_loss, position_ball_on_paddle
from .game_loop_physics_restart import (
    set_random_ball_angle,
    handle_game_restart_training,
    handle_paddle_side_collision,
    handle_all_lives_lost_after_ball_loss,
    apply_restart_result,
    handle_victory_check,
)

# Импорты для callback реакции времени
try:
    from ai.reaction_time_metrics import on_ball_intercepted
except ImportError:
    on_ball_intercepted = None

__all__ = [
    # Фасадные функции
    "process_ball_physics_and_collisions",
    "position_ball_on_paddle",
    # Низкоуровневые функции, которые исторически импортировались из этого модуля
    "update_ball_physics",
    "check_paddle_collisions",
    "handle_paddle_top_bounce",
    "handle_ball_stuck",
    "check_brick_collisions",
    "handle_ball_loss",
    # Рестарты/победа/жизни
    "set_random_ball_angle",
    "handle_game_restart_training",
    "handle_paddle_side_collision",
    "handle_all_lives_lost_after_ball_loss",
    "apply_restart_result",
    "handle_victory_check",
]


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
    """
    import time as _physics_time
    _pt0 = _physics_time.time()
    if not game_started:
        return False, None, None, None, None, None, None, None, None, None, None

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

    _t_paddle_coll = _physics_time.time()
    ball_hits_paddle_top, ball_hits_paddle_side, ball_stuck = check_paddle_collisions(
        ball,
        paddle,
        frame_counter,
        game_started,
        training_mode,
        ai_player,
        logger,
    )
    _t_paddle_check = _physics_time.time()
    _paddle_check_ms = (_t_paddle_check - _t_paddle_coll) * 1000
    
    # DEBUG: Log paddle collision results
    logger.debug(
        f"[PHYSICS] ball_hits_paddle_top={ball_hits_paddle_top}, ball_hits_paddle_side={ball_hits_paddle_side}, ball_stuck={ball_stuck}, ball_vel_y={ball.vel_y}"
    )

    if ball_hits_paddle_side:
        _side_t0 = _physics_time.time()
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
        _side_ms = (_physics_time.time() - _side_t0) * 1000
        if _side_ms > 100:
            print(f"[TIMING] frame {frame_counter}: handle_paddle_side_collision {_side_ms:.1f}ms")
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

    if ball_stuck:
        _stuck_t0 = _physics_time.time()
        handle_ball_stuck(
            ball,
            paddle,
            frame_counter,
            game_started,
            training_mode,
            ai_player,
            logger,
        )
        _stuck_ms = (_physics_time.time() - _stuck_t0) * 1000
        if _stuck_ms > 100:
            print(f"[TIMING] frame {frame_counter}: handle_ball_stuck {_stuck_ms:.1f}ms")
        return False, None, None, None, None, None, None, None, None, None, None

    if ball_hits_paddle_top:
        _bounce_t0 = _physics_time.time()
        handle_paddle_top_bounce(
            ball,
            paddle,
            frame_counter,
            training_mode,
            ai_player,
            logger,
            bricks,
        )
        _bounce_ms = (_physics_time.time() - _bounce_t0) * 1000
        if _bounce_ms > 100:
            print(f"[TIMING] frame {frame_counter}: handle_paddle_top_bounce {_bounce_ms:.1f}ms")
        # Вызываем callback для обновления метрик реакции
        if on_ball_intercepted:
            on_ball_intercepted(
                ball_x=ball.rect.centerx,
                ball_y=ball.rect.centery,
                paddle_x=paddle.rect.centerx,
                paddle_y=paddle.rect.top,
            )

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
    _loss_ms = (_physics_time.time() - _t_paddle_check) * 1000

    if ball_lost:
        lives_left -= 1
        if ai_player is not None:
            ai_player.on_ball_lost()
        if ball.current_speed > BALL_SPEED_MIN:
            speed_before = ball.current_speed
            ball.decrease_speed()
            if ai_player is not None:
                if hasattr(ai_player, "training_parameters"):
                    ai_player.training_parameters["ball_speed"] = ball.current_speed
                if hasattr(ai_player, "performance_metrics"):
                    ai_player.performance_metrics["current_ball_speed"] = ball.current_speed
            logger.info(
                f"[SPEED TRACK] Потеря мяча #{4 - lives_left}! "
                f"Скорость: {speed_before} -> {ball.current_speed} "
                f"(lives_left={lives_left})"
            )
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

    _brick_check_t0 = _physics_time.time()
    score_increase, _ = check_brick_collisions(
        ball,
        bricks,
        frame_counter,
        training_mode,
        ai_player,
        logger,
    )
    _brick_check_ms = (_physics_time.time() - _brick_check_t0) * 1000
    if _brick_check_ms > 100:
        print(f"[TIMING] frame {frame_counter}: check_brick_collisions {_brick_check_ms:.1f}ms")
    score += score_increase

    # DEBUG: Логируем параметры перед вызовом handle_victory_check
    logger.debug(
        f"[VICTORY_CHECK CALL] training_rounds={training_rounds} (type={type(training_rounds)}), "
        f"ai_player={ai_player} (type={type(ai_player) if ai_player else None})"
    )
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
        training_rounds,
        settings_manager,
    )
    # DEBUG: Логируем результат handle_victory_check
    logger.debug(
        f"[HANDLE_VICTORY_CHECK] RESULT - should_exit={should_exit}, "
        f"new_paddle={new_paddle is not None}, new_ai_player type={type(new_ai_player) if new_ai_player else None}, "
        f"new_training_rounds type={type(new_training_rounds) if new_training_rounds is not None else None}, value={new_training_rounds}"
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
