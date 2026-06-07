"""
Потеря мяча и позиционирование мяча на платформе в отдельном модуле,
выделенном из game_loop_physics.py.
"""

import sys
from typing import Any, Optional, Tuple

try:
    from ai.ai_player import AIPlayer

    from .game_config import BALL_SIZE, PADDLE_SPEED, PADDLE_WIDTH
    from .game_models import Ball, Paddle
except ImportError:
    from ai.ai_player import AIPlayer
    from game.game_config import BALL_SIZE, PADDLE_SPEED, PADDLE_WIDTH
    from game.game_models import Ball, Paddle


def handle_ball_loss(
    ball: Ball,
    paddle: Paddle,
    ball_hits_paddle_top: bool,
    frame_counter: int,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
    bricks: list,
) -> Tuple[bool, bool]:
    """
    Returns:
        Tuple: (ball_lost, should_reset_ball)
    """
    if ball.rect.bottom > paddle.rect.top and not ball_hits_paddle_top:
        if frame_counter <= 3:
            logger.debug(f"[AI DEBUG] Мяч потерян! Обрабатываем...")

        if training_mode and ai_player is not None:
            if not getattr(sys, "frozen", False):
                ball_x = ball.rect.centerx
                ball_y = ball.rect.centery
                ball_bottom = ball.rect.bottom
                paddle_x = paddle.rect.centerx
                paddle_top = paddle.rect.top
                paddle_left = paddle.rect.left
                paddle_right = paddle.rect.right
                ball_vel_x = ball.vel_x
                ball_vel_y = ball.vel_y
                ball_speed = ball.get_speed()

                optimal_x = (
                    ai_player.get_optimal_paddle_position()
                    if hasattr(ai_player, "get_optimal_paddle_position")
                    else paddle_x
                )
                distance_to_optimal = (
                    abs(paddle_x - optimal_x) if optimal_x is not None else 0
                )

                predicted_landing_x = None
                prediction_error = None
                try:
                    if hasattr(ai_player, "trajectory_predictor") and hasattr(
                        ai_player, "current_game_state"
                    ):
                        current_state = ai_player.current_game_state
                        if current_state is not None:
                            try:
                                intersection_point = ai_player.trajectory_predictor.predict_paddle_intersection(
                                    current_state, paddle.rect.centery
                                )
                                if intersection_point:
                                    predicted_landing_x = intersection_point.x
                                    prediction_error = abs(
                                        ball_x - predicted_landing_x
                                    )
                            except Exception:
                                try:
                                    if hasattr(
                                        ai_player,
                                        "_predict_exact_landing_position",
                                    ):
                                        predicted_landing_x = (
                                            ai_player._predict_exact_landing_position()
                                        )
                                        prediction_error = abs(
                                            ball_x - predicted_landing_x
                                        )
                                except Exception:
                                    logger.debug(
                                        "[BALL LOST] Fallback landing prediction also failed"
                                    )
                except Exception:
                    logger.debug(
                        "[BALL LOST] Trajectory prediction failed during ball loss diagnosis"
                    )

                separation_zone_start = (
                    ai_player.separation_zone_tracker.separation_zone_start
                    if hasattr(ai_player, "separation_zone_tracker")
                    else 226
                )
                paddle_zone_start = (
                    ai_player.separation_zone_tracker.paddle_zone_start
                    if hasattr(ai_player, "separation_zone_tracker")
                    else 540
                )

                base_speed = PADDLE_SPEED
                adjusted_speed = (
                    ai_player.get_adjusted_paddle_speed(base_speed)
                    if hasattr(ai_player, "get_adjusted_paddle_speed")
                    else base_speed
                )

                ball_was_in_separation_zone = (
                    separation_zone_start <= ball_y < paddle_zone_start
                )
                horizontal_distance = abs(ball_x - paddle_x)

                paddle_zone_size = PADDLE_WIDTH / 3
                ball_offset_from_paddle_center = ball_x - paddle_x
                if ball_offset_from_paddle_center < -paddle_zone_size:
                    ball_zone = "LEFT (слева от платформы)"
                elif ball_offset_from_paddle_center > paddle_zone_size:
                    ball_zone = "RIGHT (справа от платформы)"
                else:
                    ball_zone = "CENTER (над платформой)"

                ball_hit_paddle = (
                    paddle_left <= ball_x <= paddle_right
                    and ball_bottom >= paddle_top
                    and ball_bottom <= paddle_top + 5
                )

                # Определяем краткую причину потери для консоли
                ball_offset_from_paddle_center = ball_x - paddle_x
                paddle_zone_size = PADDLE_WIDTH / 3
                if ball_offset_from_paddle_center < -paddle_zone_size:
                    loss_reason = f"Мяч слева: offset={ball_offset_from_paddle_center:.0f}px"
                elif ball_offset_from_paddle_center > paddle_zone_size:
                    loss_reason = f"Мяч справа: offset={ball_offset_from_paddle_center:.0f}px"
                else:
                    loss_reason = f"Мяч над платформой: offset={ball_offset_from_paddle_center:.0f}px"

                # Всегда добавляем информацию о расстоянии до оптимальной позиции
                loss_reason += f", расст. до цели={distance_to_optimal:.0f}px"

                # Выводим краткую причину в консоль
                print(f"❌❌❌ [BALL LOST] {loss_reason}")

                # Детальная информация в лог
                logger.info(
                    f"[BALL LOST DIAGNOSIS] "
                    f"Мяч: pos=({ball_x:.1f}, {ball_y:.1f}) vel=({ball_vel_x:.1f}, {ball_vel_y:.1f}) speed={ball_speed:.1f}, "
                    f"Платформа: center_x={paddle_x:.1f} top={paddle_top:.1f}, "
                    f"Расстояние: horizontal={horizontal_distance:.1f}px vertical={ball_bottom - paddle_top:.1f}px, "
                    f"optimal_x={optimal_x:.1f} distance_to_optimal={distance_to_optimal:.1f}px"
                )

                if hasattr(ai_player, "_logger"):
                    ai_player._logger.warning(
                        f"[BALL LOST PREDICTION] "
                        f"Фактическая позиция мяча: {ball_x:.1f}px, "
                        f"Предсказанная позиция: {predicted_landing_x:.1f}px (ошибка: {prediction_error:.1f}px), "
                        f"Позиция платформы: {paddle_x:.1f}px, "
                        f"Целевая позиция: {optimal_x:.1f}px, "
                        f"Мяч пролетел мимо на: {abs(ball_x - paddle_x):.1f}px"
                    )

        if training_mode and ai_player is not None:
            ai_result = {
                "action_type": "ball_lost",
                "success": False,
                "confidence": 0.0,
                "ball_speed": ball.get_speed(),
                "remaining_bricks": len(bricks),
            }
            ai_player.learn_from_result(ai_result)
            ai_player._log_paddle_movement(
                paddle.rect.centerx,
                paddle.rect.centerx,
                f"ПОТЕРЯ МЯЧА: мяч ниже платформы. Мяч Y={ball.rect.bottom}, Платформа top={paddle.rect.top}",
                0.0,
            )
            ai_player._reset_game_state_trackers()

        return True, True

    return False, False


def position_ball_on_paddle(
    ball: Ball, paddle: Paddle, game_started: bool
) -> None:
    if not game_started:
        ball.rect.center = paddle.rect.midtop
        ball.rect.y -= BALL_SIZE
