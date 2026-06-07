"""
AI-специфичная обработка отскока — реакция, предсказание, траектория, обучение.
"""

import logging
from typing import Any, Optional

try:
    from ai.ai_player import AIPlayer

    from .game_config import BALL_SIZE
    from .game_models import Ball, Paddle
except ImportError:
    from ai.ai_player import AIPlayer
    from game.game_config import BALL_SIZE
    from game.game_models import Ball, Paddle

_reaction_logger = logging.getLogger("reaction_debug")
_trajectory_logger = logging.getLogger("trajectory_debug")


def _track_reaction_time(
    ai_player: Optional[AIPlayer], ball: Ball, paddle: Paddle
) -> None:
    _reaction_logger.debug(
        f"[GAME PHYSICS] 🏓 ПОПАЛИ В ПЛАТФОРМУ! Успешный отскок мяча!"
    )
    _reaction_logger.debug(
        f"[GAME PHYSICS] Checking: ai_player={ai_player is not None}, "
        f"hasattr={hasattr(ai_player, 'reaction_time_tracker') if ai_player else False}, "
        f"is_not_none={ai_player.reaction_time_tracker is not None if ai_player else False}"
    )

    if (
        ai_player is not None
        and hasattr(ai_player, "reaction_time_tracker")
        and ai_player.reaction_time_tracker is not None
    ):
        _reaction_logger.debug(
            f"[GAME PHYSICS] ✅ ВСЕ УСЛОВИЯ ПРОЙДЕНЫ! "
            f"ВЫЗЫВАЕМ on_ball_intercepted(True)!"
        )

        ai_player.reaction_time_tracker.on_ball_intercepted(success=True)
        ai_player.reaction_time_tracker.on_ball_bounce()

        _reaction_logger.debug(
            f"[GAME PHYSICS] ✅ ✅ ✅ УСПЕШНЫЙ ПЕРЕХВАТ ЗАРЕГИСТРИРОВАН!"
        )
    else:
        _reaction_logger.debug(
            f"[GAME PHYSICS] ❌ Условие не пройдено! Регистрация пропущена!"
        )

    if ai_player is not None:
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


def _predict_bounce_landing(
    ball: Ball,
    paddle: Paddle,
    ai_player: Optional[AIPlayer],
    logger: Any,
    offset: float,
    offset_px: float,
) -> None:
    if ai_player is not None:
        try:
            predicted_landing_x = None
            if (
                hasattr(ai_player, "trajectory_predictor")
                and hasattr(ai_player, "current_game_state")
                and ai_player.current_game_state is not None
            ):
                try:
                    intersection_point = (
                        ai_player.trajectory_predictor
                        .predict_paddle_intersection(
                            ai_player.current_game_state,
                            paddle.rect.centery,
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
                        logger.debug(
                            "[BALL BOUNCE] Fallback landing prediction "
                            "also failed"
                        )

            actual_ball_x = ball.rect.centerx
            actual_paddle_x = paddle.rect.centerx

            if predicted_landing_x is not None:
                speed = ball.get_speed()
                new_vel_x = int(offset * speed)
                prediction_error = abs(
                    actual_ball_x - predicted_landing_x
                )
                logger.info(
                    f"[BALL BOUNCE SUCCESS] [OK] Мяч успешно отскочил "
                    f"от платформы! "
                    f"Позиция мяча: {actual_ball_x:.1f}px, "
                    f"Скорость мяча: вх({ball.vel_x:.0f},{ball.vel_y:.0f}) "
                    f"исх({new_vel_x:.0f},{-speed:.0f}) speed={speed:.0f}, "
                    f"offset={offset:.2f}, "
                    f"Предсказано: {predicted_landing_x:.1f}px, "
                    f"Ошибка: {prediction_error:.1f}px, "
                    f"Платформа: {actual_paddle_x:.1f}px"
                )
            else:
                speed = ball.get_speed()
                new_vel_x = int(offset * speed)
                logger.info(
                    f"[BALL BOUNCE SUCCESS] [OK] Мяч успешно отскочил "
                    f"от платформы! "
                    f"Позиция мяча: {actual_ball_x:.1f}px, "
                    f"Скорость мяча: вх({ball.vel_x:.0f},{ball.vel_y:.0f}) "
                    f"исх({new_vel_x:.0f},{-speed:.0f}) speed={speed:.0f}, "
                    f"offset={offset:.2f}, "
                    f"Предсказано: НЕ ДОСТУПНА, "
                    f"Платформа: {actual_paddle_x:.1f}px"
                )
        except Exception as e:
            logger.debug(
                f"[BALL BOUNCE LOG ERROR] Ошибка логирования: {e}"
            )


def _log_bounce_trajectory(
    ball: Ball,
    paddle: Paddle,
    ai_player: Optional[AIPlayer],
    logger: Any,
    frame_counter: int,
    offset_px: float,
) -> None:
    actual_offset = offset_px / (paddle.rect.width / 2)
    if (
        ai_player is not None
        and hasattr(ai_player, "trajectory_predictor")
        and ai_player.trajectory_predictor is not None
        and hasattr(ai_player, "current_game_state")
        and ai_player.current_game_state is not None
    ):
        try:
            from ai.game_state import Point as GSPoint

            gs = ai_player.current_game_state
            gs.paddle_position.x = paddle.rect.centerx
            gs.ball_position = GSPoint(
                ball.rect.centerx, ball.rect.centery
            )
            trajectory = (
                ai_player.trajectory_predictor
                .get_optimized_trajectory(gs, 500)
            )
            if trajectory:
                post_count = 0
                fifth_above = None
                for pt in trajectory:
                    if pt.y < paddle.rect.top - BALL_SIZE:
                        post_count += 1
                        if post_count == 5:
                            fifth_above = pt
                            break
                _trajectory_logger.warning(
                    f"[TRAJECTORY DEBUG] Отскок кадр={frame_counter} | "
                    f"факт: offset={actual_offset:.3f} "
                    f"vel=({ball.vel_x},{ball.vel_y}) | "
                    f"5-я: ({fifth_above.x:.0f},{fifth_above.y:.0f})"
                    if fifth_above
                    else
                    f"[TRAJECTORY DEBUG] Отскок кадр={frame_counter} | "
                    f"факт: offset={actual_offset:.3f} "
                    f"vel=({ball.vel_x},{ball.vel_y}) | НЕТ 5-й точки"
                )
        except Exception:
            logger.debug(
                "[BOUNCE] Trajectory debug logging failed "
                "(non-critical)"
            )


def _update_ai_after_bounce(
    ball: Ball,
    paddle: Paddle,
    ai_player: Optional[AIPlayer],
    bricks: list,
    offset: float,
) -> None:
    if ai_player is not None:
        if hasattr(ai_player, "_frozen_post"):
            del ai_player._frozen_post
        ai_result = {
            "action_type": "paddle_bounce",
            "success": True,
            "confidence": 0.8,
            "movement_distance": abs(offset * paddle.rect.width),
            "ball_speed": ball.get_speed(),
            "remaining_bricks": len(bricks),
        }

        ai_player.learn_from_result(ai_result)
        ai_player._reevaluate_after_bounce()
