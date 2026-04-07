"""
Столкновения с платформой и реакции (отскок/залипание) в отдельном модуле,
выделенном из game_loop_physics.py.
"""

import random
import sys
from typing import Tuple, Optional, Any

try:
    from .game_config import BALL_SIZE, SCREEN_WIDTH
    from .game_models import Ball, Paddle
    from ai.ai_player import AIPlayer
except ImportError:
    from game.game_config import BALL_SIZE, SCREEN_WIDTH
    from game.game_models import Ball, Paddle
    from ai.ai_player import AIPlayer


def check_paddle_collisions(
    ball: Ball,
    paddle: Paddle,
    frame_counter: int,
    game_started: bool,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
) -> Tuple[bool, bool, bool]:
    """
    Returns:
        Tuple: (ball_hits_paddle_top, ball_hits_paddle_side, ball_stuck)
    """
    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Проверяем столкновения с платформой...")

    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Вычисляем ball_hits_paddle_top...")
    try:
        just_bounced = getattr(ball, "_just_bounced", False)
        bounce_frame = getattr(ball, "_bounce_frame", -1)
        if just_bounced and (
            bounce_frame == frame_counter or bounce_frame == frame_counter - 1
        ):
            ball_hits_paddle_top = False
        else:
            # ✅ ИСПРАВЛЕНИЕ: Добавлен допуск +8 пикселей для компенсации разницы координат
            distance = ball.rect.bottom - paddle.rect.top
            ball_hits_paddle_top = (
                ball.rect.colliderect(paddle.rect)
                and ball.vel_y > 0
                and paddle.rect.left - 15 <= ball.rect.centerx <= paddle.rect.right + 15
                and ball.rect.bottom >= paddle.rect.top - 8
                and ball.rect.bottom <= paddle.rect.top + 22
                and ball.rect.top < paddle.rect.top + 18
            )

            # ✅ Детальное логирование разницы координат
            import logging

            collision_logger = logging.getLogger("collision_debug")
            collision_logger.debug(
                f"[COLLISION CHECK] ball.bottom={ball.rect.bottom:.1f} paddle.top={paddle.rect.top:.1f} "
                f"distance={distance:.1f}px ball.top={ball.rect.top:.1f} "
                f"vel_y={ball.vel_y} result={ball_hits_paddle_top}"
            )
        if frame_counter <= 3:
            logger.debug(f"[AI DEBUG] ball_hits_paddle_top={ball_hits_paddle_top}")
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка в вычислении ball_hits_paddle_top: {e}")
            import traceback

            traceback.print_exc()
        raise

    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Вычисляем ball_hits_paddle_side...")
    try:
        ball_hits_paddle_side = (
            ball.rect.colliderect(paddle.rect)
            and ball.vel_y > 0
            and not ball_hits_paddle_top
            and (
                (
                    ball.rect.right >= paddle.rect.left
                    and ball.rect.right <= paddle.rect.left + 10
                    and ball.rect.centerx < paddle.rect.left
                )
                or (
                    ball.rect.left <= paddle.rect.right
                    and ball.rect.left >= paddle.rect.right - 10
                    and ball.rect.centerx > paddle.rect.right
                )
                or (
                    ball.rect.bottom < paddle.rect.top
                    and (
                        ball.rect.centerx < paddle.rect.left
                        or ball.rect.centerx > paddle.rect.right
                    )
                )
            )
        )
        if frame_counter <= 3:
            logger.debug(f"[AI DEBUG] ball_hits_paddle_side={ball_hits_paddle_side}")
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка в вычислении ball_hits_paddle_side: {e}")
            import traceback

            traceback.print_exc()
        raise

    if frame_counter <= 3:
        logger.debug(
            f"[AI DEBUG] ball_hits_paddle_side={ball_hits_paddle_side}, ball_hits_paddle_top={ball_hits_paddle_top}"
        )

    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Проверяем прилипание мяча...")
    try:
        ball_stuck = (
            ball.rect.colliderect(paddle.rect)
            and ball.vel_y == 0
            and not ball_hits_paddle_top
            and game_started
        )
        if frame_counter <= 3:
            logger.debug(f"[AI DEBUG] ball_stuck={ball_stuck}")
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка в вычислении ball_stuck: {e}")
            import traceback

            traceback.print_exc()
        ball_stuck = False

    return ball_hits_paddle_top, ball_hits_paddle_side, ball_stuck


def handle_paddle_top_bounce(
    ball: Ball,
    paddle: Paddle,
    frame_counter: int,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
    bricks: list,
) -> None:
    # ✅ ИСПРАВЛЕНИЕ: СНАЧАЛА регистрируем перехват ПОКА мяч еще касается платформы!
    import logging

    debug_logger = logging.getLogger("reaction_debug")

    debug_logger.debug(f"[GAME PHYSICS] 🏓 ПОПАЛИ В ПЛАТФОРМУ! Успешный отскок мяча!")
    debug_logger.debug(
        f"[GAME PHYSICS] Checking: ai_player={ai_player is not None}, hasattr={hasattr(ai_player, 'reaction_time_tracker') if ai_player else False}, is_not_none={ai_player.reaction_time_tracker is not None if ai_player else False}"
    )

    if (
        ai_player is not None
        and hasattr(ai_player, "reaction_time_tracker")
        and ai_player.reaction_time_tracker is not None
    ):
        debug_logger.debug(
            f"[GAME PHYSICS] ✅ ВСЕ УСЛОВИЯ ПРОЙДЕНЫ! ВЫЗЫВАЕМ on_ball_intercepted(True)!"
        )

        # Сначала регистрируем успешный перехват мяча
        ai_player.reaction_time_tracker.on_ball_intercepted(success=True)
        # Только после этого сбрасываем состояние для следующего цикла
        ai_player.reaction_time_tracker.on_ball_bounce()

        debug_logger.debug(
            f"[GAME PHYSICS] ✅ ✅ ✅ УСПЕШНЫЙ ПЕРЕХВАТ ЗАРЕГИСТРИРОВАН!"
        )
    else:
        debug_logger.debug(
            f"[GAME PHYSICS] ❌ Условие не пройдено! Регистрация пропущена!"
        )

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
            "PADDLE_TOP_HIT",
        )

    paddle_center = paddle.rect.centerx
    ball_center = ball.rect.centerx
    offset = (ball_center - paddle_center) / (paddle.rect.width / 2)
    offset = max(-1.0, min(1.0, offset))

    if training_mode and ai_player is not None:
        try:
            predicted_landing_x = None
            if (
                hasattr(ai_player, "trajectory_predictor")
                and hasattr(ai_player, "current_game_state")
                and ai_player.current_game_state is not None
            ):
                try:
                    intersection_point = (
                        ai_player.trajectory_predictor.predict_paddle_intersection(
                            ai_player.current_game_state, paddle.rect.centery
                        )
                    )
                    if intersection_point:
                        predicted_landing_x = intersection_point.x
                except Exception:
                    try:
                        predicted_landing_x = (
                            ai_player._predict_exact_landing_position()
                        )
                    except Exception:
                        pass

            actual_ball_x = ball.rect.centerx
            actual_paddle_x = paddle.rect.centerx

            if predicted_landing_x is not None:
                prediction_error = abs(actual_ball_x - predicted_landing_x)
                logger.info(
                    f"[BALL BOUNCE SUCCESS] [OK] Мяч успешно отскочил от платформы! "
                    f"Фактическая позиция мяча: {actual_ball_x:.1f}px, "
                    f"Предсказанная позиция: {predicted_landing_x:.1f}px, "
                    f"Ошибка предсказания: {prediction_error:.1f}px, "
                    f"Позиция платформы: {actual_paddle_x:.1f}px, "
                    f"Смещение от центра: {offset:.2f}"
                )
            else:
                logger.info(
                    f"[BALL BOUNCE SUCCESS] [OK] Мяч успешно отскочил от платформы! "
                    f"Фактическая позиция мяча: {actual_ball_x:.1f}px, "
                    f"Предсказанная позиция: НЕ ДОСТУПНА, "
                    f"Позиция платформы: {actual_paddle_x:.1f}px, "
                    f"Смещение от центра: {offset:.2f}"
                )
        except Exception as e:
            logger.debug(f"[BALL BOUNCE LOG ERROR] Ошибка логирования: {e}")

    ball.bounce_vertical()
    if ball.vel_y >= 0:
        ball.vel_y = -ball.get_speed()
    ball.vel_x = int(offset * ball.get_speed())

    ball_radius = BALL_SIZE // 2
    min_distance = abs(ball.vel_y) + 10
    ball.rect.centery = paddle.rect.top - ball_radius - min_distance

    if ball.rect.colliderect(paddle.rect):
        ball.rect.centery = paddle.rect.top - ball_radius - (min_distance + 10)
    if ball.rect.bottom >= paddle.rect.top:
        ball.rect.centery = paddle.rect.top - ball_radius - (min_distance + 5)

    ball._just_bounced = True
    if not hasattr(ball, "_bounce_frame"):
        ball._bounce_frame = 0
    ball._bounce_frame = frame_counter

    min_horizontal_speed = max(2, ball.get_speed() // 2)
    if abs(ball.vel_x) < min_horizontal_speed:
        if ball.rect.centerx < SCREEN_WIDTH // 2:
            ball.vel_x = min_horizontal_speed
        else:
            ball.vel_x = -min_horizontal_speed
        ball.vel_x += random.choice([-1, 0, 1])

    if not hasattr(ball, "_last_vel_x"):
        ball._last_vel_x = 0
    if abs(ball._last_vel_x) <= 1 and abs(ball.vel_x) <= 1:
        ball.vel_x = random.choice([-min_horizontal_speed, min_horizontal_speed])
    ball._last_vel_x = ball.vel_x

    max_horizontal = ball.get_speed()
    ball.vel_x = max(-max_horizontal, min(max_horizontal, ball.vel_x))

    max_attempts = 5
    for attempt in range(max_attempts):
        if ball.rect.colliderect(paddle.rect) or ball.rect.bottom >= paddle.rect.top:
            ball.rect.centery = paddle.rect.top - ball_radius - (25 + attempt * 5)
        else:
            break

    if ball.vel_y == 0:
        ball.vel_y = -ball.get_speed()
    elif ball.vel_y >= 0:
        ball.vel_y = -ball.get_speed()
    if abs(ball.vel_y) < ball.get_speed():
        ball.vel_y = -ball.get_speed()

    if training_mode and ai_player is not None:
        ai_result = {
            "action_type": "paddle_bounce",
            "success": True,
            "confidence": 0.8,
            "movement_distance": abs(offset * paddle.rect.width),
            "ball_speed": ball.get_speed(),
            "remaining_bricks": len(bricks),
        }
        print(
            f"[PHYSICS DEBUG] Calling learn_from_result and _reevaluate_after_bounce, training_mode={training_mode}, ai_player is not None={ai_player is not None}"
        )
        ai_player.learn_from_result(ai_result)
        ai_player._reevaluate_after_bounce()
    else:
        logger.debug(
            f"[PHYSICS] NOT calling _reevaluate_after_bounce! training_mode={training_mode}, ai_player is not None={ai_player is not None}"
        )


def handle_ball_stuck(
    ball: Ball,
    paddle: Paddle,
    frame_counter: int,
    game_started: bool,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
) -> None:
    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Мяч прилип! Обрабатываем...")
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
            "BALL_STUCK_DETECTED",
        )

    ball_radius = BALL_SIZE // 2
    ball.rect.centery = paddle.rect.top - ball_radius - 15
    if ball.rect.colliderect(paddle.rect):
        ball.rect.centery = paddle.rect.top - ball_radius - 25
    if ball.vel_y <= 0:
        ball.vel_y = -ball.get_speed()
    if abs(ball.vel_x) < 2:
        ball.vel_x = random.choice([-ball.get_speed(), ball.get_speed()])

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
            "BALL_STUCK_FIXED",
        )
