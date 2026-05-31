"""
Collision/loss handling extracted from game_loop_physics_restart.py.
"""

from .game_loop_physics_restart_training import handle_game_restart_training

"""
Логика перезапуска игры, обработки потери жизней и победы
в отдельном модуле, выделенном из game_loop_physics.py.
"""

import math
import random
import sys
import threading
import time
from typing import Tuple, Optional, Any

from .game_config import (
    BRICK_COLS,
    BRICK_ROWS,
    MAX_LIVES,
    BALL_SPEED_MAX,
    BALL_SPEED_DEFAULT,
    BALL_SPEED_MIN,
    BALL_SPEED_REDUCTION_ON_LOSS,
    RANDOM_BALL_START_DIRECTION,
    BALL_SIZE,
)
from .game_models import Ball, Paddle
from .game_utils import build_bricks
from ai.ai_player import AIPlayer
from . import game_state
def handle_paddle_side_collision(
    ball: Ball,
    paddle: Paddle,
    lives_left: int,
    game_over: bool,
    frame_counter: int,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
    bricks: list,
    score: int,
    game_start_time: float,
    settings_manager: Any,
) -> Tuple[
    bool,
    int,
    bool,
    Optional[Paddle],
    Optional[Ball],
    Optional[list],
    Optional[int],
    Optional[AIPlayer],
    Optional[float],
]:
    """
    Обрабатывает боковое столкновение мяча с платформой (потеря мяча).

    Args:
        ball: Объект мяча
        paddle: Объект платформы
        lives_left: Текущее количество жизней
        game_over: Флаг окончания игры
        frame_counter: Счетчик кадров
        training_mode: Режим обучения
        ai_player: Объект AI игрока
        logger: Логгер
        bricks: Список кирпичей
        score: Текущий счет
        game_start_time: Время начала игры
        settings_manager: Менеджер настроек

    Returns:
        Tuple: (should_continue, new_lives_left, new_game_over, new_paddle, new_ball, new_bricks, new_score, new_ai_player, new_game_start_time)
        should_continue: Продолжить обработку кадра (False если нужно пропустить)
        new_lives_left: Новое количество жизней
        new_game_over: Новый флаг окончания игры
        new_paddle: Новая платформа (если перезапуск)
        new_ball: Новый мяч (если перезапуск)
        new_bricks: Новые кирпичи (если перезапуск)
        new_score: Новый счет (если перезапуск)
        new_ai_player: Новый AI игрок (если перезапуск)
        new_game_start_time: Новое время начала игры (если перезапуск)
    """
    if frame_counter <= 3:
        logger.debug(
            f"[AI DEBUG] ball_hits_paddle_side=True, обрабатываем боковое столкновение"
        )
    # Мяч попал на боковую сторону платформы - это потеря мяча
    new_lives_left = lives_left - 1
    # ✅ ИСПРАВЛЕНО: Скорость уже уменьшается в game_loop_physics.py строка 226
    # Убрали дублирующий вызов который снижал скорость в 2 раза больше чем нужно
    if new_lives_left > 0:
        # КРИТИЧНО: Правильно сбрасываем мяч после бокового удара
        ball.reset(paddle.rect)
        # КРИТИЧНО: Принудительно устанавливаем мяч ВЫШЕ платформы, чтобы избежать прилипания
        ball_radius = BALL_SIZE // 2
        ball.rect.centery = paddle.rect.top - ball_radius - 5
        # КРИТИЧНО: Убеждаемся, что мяч не находится внутри платформы
        if ball.rect.colliderect(paddle.rect):
            ball.rect.centery = paddle.rect.top - ball_radius - 15
        # КРИТИЧНО: Сбрасываем все трекеры после бокового удара
        if training_mode and ai_player is not None:
            ai_player._reset_game_state_trackers()

        # Логируем потерю мяча из-за бокового удара
        if training_mode and ai_player is not None:
            ai_result = {
                "action_type": "paddle_side_hit",
                "success": False,
                "confidence": 0.0,
                "ball_speed": ball.get_speed(),
                "remaining_bricks": len(bricks),
            }
            ai_player.learn_from_result(ai_result)
            ai_player._log_paddle_movement(
                paddle.rect.centerx,
                paddle.rect.centerx,
                f"ПОТЕРЯ МЯЧА: боковой удар о платформу. Мяч X={ball.rect.centerx}, "
                f"Платформа X={paddle.rect.centerx}, Платформа left={paddle.rect.left}, right={paddle.rect.right}",
                0.0,
            )

        return True, new_lives_left, False, None, None, None, None, None, None
    else:
        # Все жизни потрачены - перезапускаем в режиме обучения
        new_game_over = True
        if training_mode and ai_player is not None:
            # Перезапускаем игру в режиме обучения
            (
                new_paddle,
                new_ball,
                new_bricks,
                new_score,
                new_lives_left,
                new_game_over,
                _,
                new_game_start_time,
            ) = handle_game_restart_training(
                ball,
                paddle,
                bricks,
                score,
                new_lives_left,
                game_start_time,
                training_mode,
                ai_player,
                settings_manager,
                logger,
                is_victory=False,
            )
            return (
                False,
                new_lives_left,
                new_game_over,
                new_paddle,
                new_ball,
                new_bricks,
                new_score,
                ai_player,
                new_game_start_time,
            )
        else:
            return (
                True,
                new_lives_left,
                new_game_over,
                None,
                None,
                None,
                None,
                None,
                None,
            )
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
            print(
                f"[GAME END] Все жизни потрачены. Игра перезапускается."
            )
    new_game_over = True
    # Рассчитываем время игры и сохраняем результат
    game_time_seconds = int(time.time() - game_start_time)

    # ⚠️ ИСПРАВЛЕНИЕ: Удалён вызов on_game_end() здесь, так как этот вызов
    # дублируется в handle_game_restart_training(), которая вызывается ниже на стр. 551.
    # Это приводило к двойному инкременту game_session_counter (+2 вместо +1).
    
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
        try:
            ai_player.learn_from_result(ai_result)
        except Exception as e:
            if not getattr(sys, "frozen", False):
                print(f"[GAME RESTART ERROR] Ошибка в learn_from_result: {e}")
                import traceback

                traceback.print_exc()

    # В режиме обучения не показываем экран результатов, сразу перезапускаем
    if training_mode and ai_player is not None:
        # Перезапускаем игру в режиме обучения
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
