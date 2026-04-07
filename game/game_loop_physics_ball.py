"""
Физика мяча (обновление) в отдельном модуле, выделенном из game_loop_physics.py.
"""

import sys
from typing import Tuple, Optional, Any

try:
    from .game_config import (
        BALL_SIZE,
        BALL_SAFETY_DISTANCE_OFFSET,
        BOUNCE_FRAME_RESET_THRESHOLD,
    )
    from .game_models import Ball, Paddle
    from ai.ai_player import AIPlayer
except ImportError:
    from game.game_config import (
        BALL_SIZE,
        BALL_SAFETY_DISTANCE_OFFSET,
        BOUNCE_FRAME_RESET_THRESHOLD,
    )
    from game.game_models import Ball, Paddle
    from ai.ai_player import AIPlayer


def update_ball_physics(
    ball: Ball,
    paddle: Paddle,
    frame_counter: int,
    game_started: bool,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
) -> Tuple[bool, bool]:
    """
    Обновляет физику мяча и проверяет базовые условия.

    Returns:
        Tuple: (ball_was_at_top, should_continue)
    """
    # КРИТИЧНО: Проверяем отскок от потолка БЕЗ попадания в кубики ПЕРЕД обновлением мяча
    ball_was_at_top = ball.rect.top <= 0 and ball.vel_y < 0

    # Сохраняем предыдущее положение мяча ДО обновления для диагностики туннелирования
    prev_ball_y = ball.rect.centery
    prev_ball_top = ball.rect.top
    prev_ball_bottom = ball.rect.bottom

    try:
        ball.update()
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка в ball.update(): {e}")
            import traceback

            traceback.print_exc()
        raise

    # КРИТИЧНО: Проверяем, не попал ли мяч обратно в платформу после ball.update()
    just_bounced = getattr(ball, "_just_bounced", False)
    bounce_frame = getattr(ball, "_bounce_frame", -1)
    # [AB_FIX] ДИАГНОСТИКА ТУННЕЛИРОВАНИЯ (для A/B):
    # Фиксируем только реальный переход через линию top платформы за один кадр:
    #   prev_bottom < paddle_top <= curr_bottom
    # плюс горизонтальная близость к платформе, чтобы убрать ложные срабатывания.
    crossed_paddle_top_between_frames = (
        ball.vel_y > 0 and prev_ball_bottom < paddle.rect.top <= ball.rect.bottom
    )
    horizontally_near_paddle = (
        paddle.rect.left - BALL_SIZE
        <= ball.rect.centerx
        <= paddle.rect.right + BALL_SIZE
    )
    if crossed_paddle_top_between_frames and horizontally_near_paddle:
        # Мяч ПРОШЕЛ через верхнюю границу платформы между кадрами.
        if ai_player is not None and hasattr(ai_player, "performance_logger"):
            ai_player.performance_logger.log_ball_paddle_positions(
                ball.rect.centerx,
                ball.rect.centery,
                ball.vel_x,
                ball.vel_y,
                paddle.rect.x,
                paddle.rect.y,
                paddle.rect.width,
                paddle.rect.height,
                f"TUNNEL_DETECTED! PREV_BOTTOM={prev_ball_bottom} PADDLE_TOP={paddle.rect.top} CURR_TOP={ball.rect.top} DISTANCE={paddle.rect.top - prev_ball_bottom}",
            )

    if (
        ball.rect.colliderect(paddle.rect)
        and ball.vel_y > 0
        and not (
            just_bounced
            and (bounce_frame == frame_counter or bounce_frame == frame_counter - 1)
        )
    ):
        ball_radius = BALL_SIZE // 2
        min_distance = abs(ball.vel_y) + ball.get_speed() + BALL_SAFETY_DISTANCE_OFFSET
        ball.rect.centery = paddle.rect.top - ball_radius - min_distance
        if ball.vel_y >= 0:
            ball.vel_y = -ball.get_speed()
        ball._just_bounced = True
        ball._bounce_frame = frame_counter

        # КРИТИЧНО: Регистрируем успешный перехват для метрик реакции
        # Это необходимо, потому что основной обработчик может не вызваться
        if (
            ai_player is not None
            and hasattr(ai_player, "reaction_time_tracker")
            and ai_player.reaction_time_tracker is not None
        ):
            try:
                ai_player.reaction_time_tracker.on_ball_bounce()
                ai_player.reaction_time_tracker.on_ball_intercepted(success=True)
            except Exception as e:
                print(
                    f"[REACTION ERROR] Failed to call on_ball_intercepted in update_ball_physics: {e}"
                )

    # Сбрасываем флаг отскока через несколько кадров
    if just_bounced and frame_counter - bounce_frame > BOUNCE_FRAME_RESET_THRESHOLD:
        ball._just_bounced = False

    # КРИТИЧНО: Защита от vel_y == 0 во время игры (кроме начального состояния)
    if game_started and ball.vel_y == 0:
        ball.vel_y = -ball.get_speed()
        if training_mode and ai_player is not None:
            ai_player.performance_logger.log_ball_paddle_positions(
                ball.rect.centerx,
                ball.rect.centery,
                ball.vel_x,
                ball.vel_y,
                paddle.rect.x,
                paddle.rect.y,
                paddle.rect.width,
                paddle.rect.height,
                "VEL_Y_ZERO_FIXED",
            )

    # Логирование координат (режим обучения)
    should_log = False
    if training_mode:
        if frame_counter % 10 == 0:
            should_log = True
        elif ball.rect.colliderect(paddle.rect) and abs(ball.vel_y) < 0.1:
            should_log = True

    if should_log and ai_player is not None:
        try:
            ai_player.performance_logger.log_ball_paddle_positions(
                ball.rect.centerx,
                ball.rect.centery,
                ball.vel_x,
                ball.vel_y,
                paddle.rect.x,
                paddle.rect.y,
                paddle.rect.width,
                paddle.rect.height,
                "frame_update",
            )
        except Exception as e:
            if not getattr(sys, "frozen", False):
                print(f"[ERROR] Ошибка в log_ball_paddle_positions: {e}")

    # Отскок от потолка (для empty_bounce_tracker)
    if ball_was_at_top and ball.vel_y > 0:
        if training_mode and ai_player is not None:
            ai_player.empty_bounce_tracker["ceiling_bounces"] += 1

    return ball_was_at_top, True
