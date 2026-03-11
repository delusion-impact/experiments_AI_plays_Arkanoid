"""
Потеря мяча и позиционирование мяча на платформе в отдельном модуле,
выделенном из game_loop_physics.py.
"""

import sys
from typing import Tuple, Optional, Any

try:
    from .game_config import BALL_SIZE, PADDLE_SPEED, PADDLE_WIDTH, MAX_LIVES
    from .game_models import Ball, Paddle
    from ai.ai_player import AIPlayer
except ImportError:
    from game.game_config import BALL_SIZE, PADDLE_SPEED, PADDLE_WIDTH, MAX_LIVES
    from game.game_models import Ball, Paddle
    from ai.ai_player import AIPlayer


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
                                    prediction_error = abs(ball_x - predicted_landing_x)
                            except Exception:
                                try:
                                    if hasattr(
                                        ai_player, "_predict_exact_landing_position"
                                    ):
                                        predicted_landing_x = (
                                            ai_player._predict_exact_landing_position()
                                        )
                                        prediction_error = abs(
                                            ball_x - predicted_landing_x
                                        )
                                except Exception:
                                    pass
                except Exception:
                    pass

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

                print(f"[BALL LOST] ========== ДИАГНОСТИКА ПОТЕРИ МЯЧА ==========")
                print(
                    f"  Мяч: pos=({ball_x:.1f}, {ball_y:.1f}) bottom={ball_bottom:.1f} "
                    f"vel=({ball_vel_x:.1f}, {ball_vel_y:.1f}) speed={ball_speed:.1f}"
                )
                print(
                    f"  Платформа: center_x={paddle_x:.1f} top={paddle_top:.1f} "
                    f"left={paddle_left:.1f} right={paddle_right:.1f}"
                )
                print(
                    f"  Расстояние: horizontal={horizontal_distance:.1f}px vertical={ball_bottom - paddle_top:.1f}px"
                )
                print(
                    f"  Мяч относительно платформы: {ball_zone} (offset={ball_offset_from_paddle_center:.1f}px)"
                )
                print(
                    f"  Мяч ударился о платформу: {ball_hit_paddle} (если False - мяч пролетел мимо)"
                )
                print(
                    f"  Целевая позиция AI: optimal_x={optimal_x:.1f} distance_to_optimal={distance_to_optimal:.1f}px"
                )
                if predicted_landing_x is not None:
                    distance_from_prediction_to_paddle = abs(predicted_landing_x - paddle_x)
                    print(
                        f"  [ПРЕДСКАЗАНИЕ] Предсказанная позиция приземления: {predicted_landing_x:.1f}px"
                    )
                    print(f"  [ПРЕДСКАЗАНИЕ] Позиция платформы: {paddle_x:.1f}px")
                    print(
                        f"  [ПРЕДСКАЗАНИЕ] Расст. предсказания до платформы: {distance_from_prediction_to_paddle:.1f}px"
                    )
                    print(
                        f"  [ПРЕДСКАЗАНИЕ] Мяч пролетел мимо на: {abs(ball_x - paddle_x):.1f}px от центра платформы"
                    )
                else:
                    print(f"  [ПРЕДСКАЗАНИЕ] Предсказанная позиция НЕ ДОСТУПНА")
                print(f"  Скорость платформы: base={base_speed} adjusted={adjusted_speed}")
                print(
                    f"  Зоны: separation_start={separation_zone_start} paddle_start={paddle_zone_start} "
                    f"ball_was_in_zone={ball_was_in_separation_zone}"
                )
                print(
                    f"  Целевая позиция установлена: {ai_player.separation_zone_tracker.target_position_set if hasattr(ai_player, 'separation_zone_tracker') else False}"
                )
                if (
                    hasattr(ai_player, "separation_zone_tracker")
                    and ai_player.separation_zone_tracker.target_position
                ):
                    target_pos = ai_player.separation_zone_tracker.target_position
                    if target_pos is not None:
                        print(
                            f"  Сохраненная целевая позиция: {target_pos:.1f} distance={abs(paddle_x - target_pos):.1f}px"
                        )
                print(f"========================================================")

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


def position_ball_on_paddle(ball: Ball, paddle: Paddle, game_started: bool) -> None:
    if not game_started:
        ball.rect.center = paddle.rect.midtop
        ball.rect.y -= BALL_SIZE

