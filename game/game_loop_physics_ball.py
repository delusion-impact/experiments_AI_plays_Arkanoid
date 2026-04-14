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
    prev_ball_x = ball.rect.centerx
    prev_ball_y = ball.rect.centery
    prev_ball_top = ball.rect.top
    prev_ball_bottom = ball.rect.bottom
    ball_radius = BALL_SIZE // 2

    # ✅ ИСПРАВЛЕНИЕ: Сначала проверяем столкновение ДО перемещения мяча
    collision_time = 1.0
    will_hit_paddle = False

    if ball.vel_y > 0:
        # Рассчитываем точное время столкновения с верхней границей платформы
        distance_to_paddle = paddle.rect.top - prev_ball_bottom
        if 0 < distance_to_paddle <= ball.vel_y:
            # Мяч достигнет платформы в этом кадре
            collision_time = distance_to_paddle / ball.vel_y if ball.vel_y > 0 else 1.0
            
            # ✅ ОБЯЗАТЕЛЬНАЯ ПРОВЕРКА: collision_time всегда должен быть в диапазоне [0, 1]
            collision_time = max(0.0, min(1.0, collision_time))
            
            # ✅ ИСПРАВЛЕНИЕ: Правильный расчет позиции нижней точки мяча в момент столкновения
            # Ранее использовался центр мяча, что давало смещение на радиус мяча
            predicted_ball_center_x = prev_ball_x + (ball.vel_x * collision_time)
            
            # Проверяем горизонтальное попадание
            horizontally_near_paddle = (
                paddle.rect.left - BALL_SIZE
                <= predicted_ball_center_x
                <= paddle.rect.right + BALL_SIZE
            )
            if horizontally_near_paddle:
                will_hit_paddle = True

    just_bounced = getattr(ball, "_just_bounced", False)
    bounce_frame = getattr(ball, "_bounce_frame", -1)

    if will_hit_paddle and not (just_bounced and (bounce_frame == frame_counter or bounce_frame == frame_counter - 1)):
        # ✅ Перемещаем мяч ТОЧНО до границы столкновения
        ball.rect.centerx = predicted_ball_center_x
        # ✅ Точка падения = точка отскока - мяч стоит ровно на поверхности платформы
        ball.rect.bottom = paddle.rect.top
        
        # ✅ Сохраняем фактическую точку отскока для отладки
        ball._last_bounce_x = predicted_ball_center_x
        ball._last_bounce_y = paddle.rect.top
        ball._predicted_collision_x = predicted_ball_center_x
        
        # ✅ Производим отскок ИМЕННО из этой точки
        if ball.vel_y >= 0:
            ball.vel_y = -ball.get_speed()
            
        ball._just_bounced = True
        ball._bounce_frame = frame_counter
    else:
        # Столкновения нет - перемещаем мяч полностью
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
        ball.vel_y > 0 and prev_ball_bottom < paddle.rect.top <= ball.rect.bottom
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
