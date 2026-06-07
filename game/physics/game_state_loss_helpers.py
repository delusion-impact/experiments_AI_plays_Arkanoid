"""
Module: game_state_loss_helpers
"""

from typing import Any, Dict, Optional

from ai.ai_player import AIPlayer

from ..game_config import (
    PADDLE_SPEED,
    PADDLE_WIDTH,
    SEPARATION_ZONE_BOTTOM,
    SEPARATION_ZONE_TOP,
)
from ..game_models import Ball, Paddle


def _collect_loss_diagnostic_data(
    ball: Ball, paddle: Paddle, ai_player: Optional[AIPlayer]
) -> Dict[str, Any]:
    """Собирает диагностические данные при потере мяча"""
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

    optimal_x = paddle_x
    if hasattr(ai_player, "get_optimal_paddle_position"):
        optimal_x = ai_player.get_optimal_paddle_position()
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
                        pass  # Secondary prediction fallback also failed — non-critical
    except Exception:
        pass  # Secondary prediction fallback also failed — non-critical

    separation_zone_start = SEPARATION_ZONE_TOP
    paddle_zone_start = SEPARATION_ZONE_BOTTOM
    if hasattr(ai_player, "separation_zone_tracker"):
        separation_zone_start = (
            ai_player.separation_zone_tracker.separation_zone_start
        )
        paddle_zone_start = ai_player.separation_zone_tracker.paddle_zone_start

    base_speed = PADDLE_SPEED
    adjusted_speed = base_speed
    if hasattr(ai_player, "get_adjusted_paddle_speed"):
        adjusted_speed = ai_player.get_adjusted_paddle_speed(base_speed)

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

    return {
        "ball_x": ball_x,
        "ball_y": ball_y,
        "ball_bottom": ball_bottom,
        "paddle_x": paddle_x,
        "paddle_top": paddle_top,
        "paddle_left": paddle_left,
        "paddle_right": paddle_right,
        "ball_vel_x": ball_vel_x,
        "ball_vel_y": ball_vel_y,
        "ball_speed": ball_speed,
        "optimal_x": optimal_x,
        "distance_to_optimal": distance_to_optimal,
        "predicted_landing_x": predicted_landing_x,
        "prediction_error": prediction_error,
        "separation_zone_start": separation_zone_start,
        "paddle_zone_start": paddle_zone_start,
        "base_speed": base_speed,
        "adjusted_speed": adjusted_speed,
        "ball_was_in_separation_zone": ball_was_in_separation_zone,
        "horizontal_distance": horizontal_distance,
        "ball_offset_from_paddle_center": ball_offset_from_paddle_center,
        "ball_zone": ball_zone,
        "ball_hit_paddle": ball_hit_paddle,
    }


def _print_loss_diagnostic_report(
    data: Dict[str, Any], ai_player: Optional[AIPlayer]
) -> None:
    """Выводит подробный диагностический отчет при потере мяча"""
    print(f"[BALL LOST] ========== ДИАГНОСТИКА ПОТЕРИ МЯЧА ==========")
    print(
        f"  Мяч: pos=({data['ball_x']:.1f}, {data['ball_y']:.1f}) bottom={data['ball_bottom']:.1f} vel=({data['ball_vel_x']:.1f}, {data['ball_vel_y']:.1f}) speed={data['ball_speed']:.1f}"
    )
    print(
        f"  Платформа: center_x={data['paddle_x']:.1f} top={data['paddle_top']:.1f} left={data['paddle_left']:.1f} right={data['paddle_right']:.1f}"
    )
    print(
        f"  Расстояние: horizontal={data['horizontal_distance']:.1f}px vertical={data['ball_bottom'] - data['paddle_top']:.1f}px"
    )
    print(
        f"  Мяч относительно платформы: {data['ball_zone']} (offset={data['ball_offset_from_paddle_center']:.1f}px)"
    )
    print(
        f"  Мяч ударился о платформу: {data['ball_hit_paddle']} (если False - мяч пролетел мимо)"
    )
    print(
        f"  Целевая позиция AI: optimal_x={data['optimal_x']:.1f} distance_to_optimal={data['distance_to_optimal']:.1f}px"
    )

    if data["predicted_landing_x"] is not None:
        distance_from_prediction_to_paddle = abs(
            data["predicted_landing_x"] - data["paddle_x"]
        )
        print(
            f"  [ПРЕДСКАЗАНИЕ] Предсказанная позиция приземления: {data['predicted_landing_x']:.1f}px"
        )
        print(f"  [ПРЕДСКАЗАНИЕ] Позиция платформы: {data['paddle_x']:.1f}px")
        print(
            f"  [ПРЕДСКАЗАНИЕ] Расст. предсказания до платформы: {distance_from_prediction_to_paddle:.1f}px"
        )
        print(
            f"  [ПРЕДСКАЗАНИЕ] Мяч пролетел мимо на: {abs(data['ball_x'] - data['paddle_x']):.1f}px от центра платформы"
        )
    else:
        print(f"  [ПРЕДСКАЗАНИЕ] Предсказанная позиция НЕ ДОСТУПНА")

    print(
        f"  Скорость платформы: base={data['base_speed']} adjusted={data['adjusted_speed']}"
    )
    print(
        f"  Зоны: separation_start={data['separation_zone_start']} paddle_start={data['paddle_zone_start']} ball_was_in_zone={data['ball_was_in_separation_zone']}"
    )

    target_pos_set = False
    if hasattr(ai_player, "separation_zone_tracker"):
        target_pos_set = ai_player.separation_zone_tracker.target_position_set
    print(f"  Целевая позиция установлена: {target_pos_set}")

    if (
        hasattr(ai_player, "separation_zone_tracker")
        and ai_player.separation_zone_tracker.target_position
    ):
        target_pos = ai_player.separation_zone_tracker.target_position
        if target_pos is not None:
            print(
                f"  Сохраненная целевая позиция: {target_pos:.1f} distance={abs(data['paddle_x'] - target_pos):.1f}px"
            )

    print(f"========================================================")


def _log_loss_to_file(
    ball_x: float,
    paddle_x: float,
    predicted_landing_x: Optional[float],
    prediction_error: Optional[float],
    optimal_x: float,
    ai_player: Optional[AIPlayer],
) -> None:
    """Логирует информацию о потере мяча в файл"""
    if hasattr(ai_player, "_logger"):
        ai_player._logger.warning(
            f"[BALL LOST PREDICTION] "
            f"Фактическая позиция мяча: {ball_x:.1f}px, "
            f"Предсказанная позиция: {predicted_landing_x:.1f}px (ошибка: {prediction_error:.1f}px), "
            f"Позиция платформы: {paddle_x:.1f}px, "
            f"Целевая позиция: {optimal_x:.1f}px, "
            f"Мяч пролетел мимо на: {abs(ball_x - paddle_x):.1f}px"
        )


def _handle_ai_training_on_loss(
    ball: Ball, paddle: Paddle, bricks: list, ai_player: AIPlayer
) -> None:
    """Обучает AI на факте потери мяча"""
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
