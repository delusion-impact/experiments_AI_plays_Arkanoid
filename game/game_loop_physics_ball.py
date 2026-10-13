"""
Физика мяча (обновление) в отдельном модуле, выделенном из game_loop_physics.py.
"""

import logging
import sys
from typing import Any, Optional, Tuple

try:
    from ai.ai_player import AIPlayer

    from .game_config import (
        BALL_SIZE,
        BOUNCE_FRAME_RESET_THRESHOLD,
    )
    from .game_models import Ball, Paddle
except ImportError:
    from ai.ai_player import AIPlayer
    from game.game_config import (
        BALL_SIZE,
        BOUNCE_FRAME_RESET_THRESHOLD,
    )
    from game.game_models import Ball, Paddle

_traj_compare_logger = logging.getLogger("trajectory_compare")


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
    prev_vel_y = ball.vel_y

    # Сохраняем предыдущее положение мяча ДО обновления для диагностики туннелирования
    # и для точного вычисления prev_ball_bottom в check_paddle_collisions
    prev_ball_bottom = ball.rect.bottom
    ball._prev_ball_bottom = prev_ball_bottom
    # ✅ ИСПРАВЛЕНИЕ 2026-05-25: Удалён pre-bounce механизм
    # Pre-bounce телепортировал мяч на платформу за кадр до столкновения,
    # что вызывало визуальное исчезновение мяча.
    # Теперь мяч движется плавно через ball.update(), а столкновение
    # обрабатывается в check_paddle_collisions + handle_paddle_top_bounce.
    just_bounced = getattr(ball, "_just_bounced", False)
    bounce_frame = getattr(ball, "_bounce_frame", -1)

    # Сохраняем frame_counter для Ball.update() (корректный last_bounce_frame)
    ball._current_frame = frame_counter

    # Сбрасываем per-frame метку потолочного отскока до обновления мяча
    if training_mode and ai_player is not None:
        ai_player.empty_bounce_tracker["ceiling_bounce_this_frame"] = False

    # Просто перемещаем мяч - никакой телепортации! [FIX2026: unique marker c7f3a9]
    try:
        ball.update()
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка в ball.update(): {e}")
            import traceback

            traceback.print_exc()
        raise

    # Диагностика туннелирования оставлена для логирования
    crossed_paddle_top_between_frames = (
        ball.vel_y > 0
        and prev_ball_bottom < paddle.rect.top <= ball.rect.bottom
    )
    horizontally_near_paddle = (
        paddle.rect.left - BALL_SIZE
        <= ball.rect.centerx
        <= paddle.rect.right + BALL_SIZE
    )
    if crossed_paddle_top_between_frames and horizontally_near_paddle:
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
        # КРИТИЧНО: Регистрируем успешный перехват для метрик реакции
        # Это необходимо, потому что основной обработчик может не вызваться
        if (
            ai_player is not None
            and hasattr(ai_player, "reaction_time_tracker")
            and ai_player.reaction_time_tracker is not None
        ):
            try:
                ai_player.reaction_time_tracker.on_ball_bounce()
                ai_player.reaction_time_tracker.on_ball_intercepted(
                    success=True
                )
            except Exception as e:
                print(
                    f"[REACTION ERROR] Failed to call on_ball_intercepted in update_ball_physics: {e}"
                )

    # Сбрасываем флаг отскока через несколько кадров
    if (
        just_bounced
        and frame_counter - bounce_frame > BOUNCE_FRAME_RESET_THRESHOLD
    ):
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

    # Отскок от потолка (для empty_bounce_tracker).
    # Счётчик НАКАПЛИВАЕТСЯ до попадания в блок/сброса уровня — иначе детектор
    # потолочного зацикливания (порог >= 2) не может сработать.
    #
    # ВАЖНО: проверять по `ball_was_at_top` (top<=0 ДО update) нельзя — при
    # speed>=10 мяч за кадр уходит от потолка на 8px, поэтому до-апдейтный
    # `top<=0 and vy<0` почти никогда не истинно, и счётчик не растёт (баг:
    # детекторы потолка молчали). Надёжный признак — сам факт отскока от
    # потолка, зафиксированный в Ball.update() (last_bounce_type/frame).
    ceiling_bounced_now = (
        ball.last_bounce_type == "ceiling"
        and ball.last_bounce_frame == frame_counter
    )
    if (ball_was_at_top and ball.vel_y > 0) or (
        ceiling_bounced_now and prev_vel_y < 0
    ):
        if training_mode and ai_player is not None:
            tracker = ai_player.empty_bounce_tracker
            tracker["ceiling_bounces"] = tracker.get("ceiling_bounces", 0) + 1
            tracker["ceiling_bounce_this_frame"] = True

    # 🔍 СОСТОЯНИЕ МЯЧА: каждые 30 кадров логируем реальную позицию и скорость
    if training_mode and frame_counter % 30 == 0 and ai_player is not None:
        try:
            gs = getattr(ai_player, "current_game_state", None)
            if gs is not None:
                pred_intersection = getattr(
                    ai_player, "_cached_intersection", None
                )
                pred_x_str = (
                    f"{pred_intersection.x:.0f}"
                    if pred_intersection
                    else "N/A"
                )
                # Формульная цель (predict_paddle_center) vs реальная позиция
                formula_target = ""
                if pred_intersection is not None:
                    ft = (
                        ai_player.trajectory_predictor.predict_paddle_center(
                            gs, pred_intersection.x
                        )
                        if hasattr(ai_player, "trajectory_predictor")
                        and ai_player.trajectory_predictor is not None
                        else None
                    )
                    if ft is not None:
                        formula_target = " formula=%3d" % ft
                _traj_compare_logger.debug(
                    "frame=%-4d real=(%3d,%3d) vel=(%3d,%3d) "
                    "paddle_cx=%3d pred_land_x=%s%s",
                    frame_counter,
                    ball.rect.centerx,
                    ball.rect.centery,
                    ball.vel_x,
                    ball.vel_y,
                    paddle.rect.centerx,
                    pred_x_str,
                    formula_target,
                )
        except Exception:
            pass  # Trajectory comparison diagnostic failed — non-critical

    return ball_was_at_top, True
