"""
Module: game_state_loss
"""

import sys
import threading
import time
from typing import Any, Dict, Optional, Tuple

from ai.ai_player import AIPlayer

from ..game_config import (
    BRICK_COLS,
    BRICK_ROWS,
    MAX_LIVES,
    PADDLE_SPEED,
    PADDLE_WIDTH,
    SEPARATION_ZONE_BOTTOM,
    SEPARATION_ZONE_TOP,
)
from ..game_models import Ball, Paddle
from .game_state_restart import handle_game_restart_training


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



    Обрабатывает потерю мяча (мяч ниже платформы).







    Args:



        ball: Объект мяча



        paddle: Объект платформы



        ball_hits_paddle_top: Мяч попал в верхнюю поверхность платформы



        frame_counter: Счетчик кадров



        training_mode: Режим обучения



        ai_player: Объект AI игрока



        logger: Логгер



        bricks: Список кирпичей







    Returns:



        Tuple: (ball_lost, should_reset_ball)



        ball_lost: Мяч потерян (True если мяч ниже платформы)



        should_reset_ball: Нужно сбросить мяч (True если нужно сбросить позицию)



    """

    # КРИТИЧНО: Проверяем потерю мяча ПОСЛЕ проверки столкновения с платформой
    # Если мяч ниже верхней границы платформы И не было столкновения - он потерян
    if ball.rect.bottom > paddle.rect.top and not ball_hits_paddle_top:
        if frame_counter <= 3:
            logger.debug(f"[AI DEBUG] Мяч потерян! Обрабатываем...")

        if training_mode and ai_player is not None:
            if not getattr(sys, "frozen", False):
                diagnostic_data = _collect_loss_diagnostic_data(
                    ball, paddle, ai_player
                )
                _print_loss_diagnostic_report(diagnostic_data, ai_player)
                _log_loss_to_file(
                    diagnostic_data["ball_x"],
                    diagnostic_data["paddle_x"],
                    diagnostic_data["predicted_landing_x"],
                    diagnostic_data["prediction_error"],
                    diagnostic_data["optimal_x"],
                    ai_player,
                )

            _handle_ai_training_on_loss(ball, paddle, bricks, ai_player)

        return True, True  # Мяч потерян, нужно сбросить

    return False, False  # Мяч не потерян


def _run_loss_ai_processing(
    ai_player: Any, ai_result: dict, score: int, game_time_seconds: int
):
    try:
        # learn_from_result is NOT called here -- duplicates _run_training_result_ai
        # (process_ai_training_result -> handle_game_restart_training -> handle_training_result
        # -> daemon thread _run_training_result_ai already calls learn_from_result)
        if not getattr(sys, "frozen", False):
            print(
                "[GAME END] Loss processed, learn_from_result skipped (handled by restart)"
            )
    except Exception:
        pass
    # on_game_end НЕ вызывается здесь — дублирует вызов из _run_training_result_ai
    # (process_ai_training_result → handle_game_restart_training → handle_training_result
    # запускает второй daemon-поток _run_training_result_ai, который тоже вызывает on_game_end).


def handle_all_lives_lost_after_ball_loss(
    ball: Ball,
    paddle: Paddle,
    bricks: list,
    score: int,
    lives_left: int,
    game_start_time: float,
    frame_counter: int,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
    settings_manager: Any,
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
]:
    """



    Обрабатывает потерю всех жизней после потери мяча (ball.rect.bottom > paddle.rect.top).







    Args:



        ball: Объект мяча



        paddle: Объект платформы



        bricks: Список кирпичей



        score: Текущий счет



        lives_left: Текущее количество жизней (должно быть 0)



        game_start_time: Время начала игры



        frame_counter: Счетчик кадров



        training_mode: Режим обучения



        ai_player: Объект AI игрока



        logger: Логгер



        settings_manager: Менеджер настроек







    Returns:



        Tuple: (should_continue, new_paddle, new_ball, new_bricks, new_score, new_lives_left, new_game_over, new_game_started, new_game_start_time, new_ai_player)



        should_continue: Продолжить обработку кадра (False если нужно пропустить)



        new_paddle: Новая платформа (если перезапуск)



        new_ball: Новый мяч (если перезапуск)



        new_bricks: Новые кирпичи (если перезапуск)



        new_score: Новый счет (если перезапуск)



        new_lives_left: Новое количество жизней (если перезапуск)



        new_game_over: Новый флаг окончания игры (если перезапуск)



        new_game_started: Новый флаг запуска игры (если перезапуск)



        new_game_start_time: Новое время начала игры (если перезапуск)



        new_ai_player: Новый AI игрок (если перезапуск)



    """

    if lives_left > 0:

        return True, None, None, None, None, None, None, None, None, None

    # КРИТИЧНО: Логируем окончание жизней

    if training_mode:

        if not getattr(sys, "frozen", False):

            print(f"[GAME END] Все жизни потрачены. Игра перезапускается.")

    new_game_over = True

    # Рассчитываем время игры и сохраняем результат

    game_time_seconds = int(time.time() - game_start_time)

    # Обучаем AI на результате игры (проигрыш)

    if training_mode and ai_player is not None:

        # В режиме обучения считаем кубики за весь матч (пока не потратятся все жизни)

        total_bricks_destroyed = (BRICK_ROWS * BRICK_COLS) - len(bricks)

        # Обновляем финальную статистику обучения

        ai_player.update_training_stats(
            total_bricks_destroyed,
            game_time_seconds,
            MAX_LIVES,  # Все жизни потрачены
        )

        ai_result = {
            "action_type": "game_end",
            "success": False,  # Игра проиграна
            "final_score": score,
            "game_duration": game_time_seconds,
            "bricks_remaining": len(bricks),
            "bricks_destroyed": total_bricks_destroyed,
            "lives_lost": MAX_LIVES,  # Все жизни потрачены
        }

        threading.Thread(
            target=_run_loss_ai_processing,
            args=(
                ai_player,
                ai_result,
                score,
                game_time_seconds,
                training_mode,
            ),
            daemon=True,
        ).start()

    # В режиме обучения не показываем экран результатов, сразу перезапускаем

    if training_mode and ai_player is not None:

        # Перезапускаем игру в режиме обучения используя модуль game_loop_physics

        (
            new_paddle,
            new_ball,
            new_bricks,
            new_score,
            new_lives_left,
            new_game_over,
            new_game_started,
            new_game_start_time,
        ) = handle_game_restart_training(
            ball,
            paddle,
            bricks,
            score,
            lives_left,
            game_start_time,
            training_mode,
            ai_player,
            settings_manager,
            logger,
            is_victory=False,
        )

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
            ai_player,
        )

    return False, None, None, None, None, None, new_game_over, None, None, None
