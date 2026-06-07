"""
Модуль логики AI для PyGameBall.py (ядро).

Содержит функции для обновления состояния AI и управления платформой.
"""

from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from ai.ai_player import AIPlayer

_ai_loop_logger = logging.getLogger(__name__)
_trajectory_debug_logger = logging.getLogger("trajectory_debug")

try:
    from ai.reaction_time_metrics import integrate_with_game_state

    from .game_config import (
        BRICK_COLS,
        BRICK_ROWS,
        MAX_LIVES,
        PADDLE_HEIGHT,
        PADDLE_WIDTH,
        SCREEN_WIDTH,
        SEPARATION_ZONE_BOTTOM,
        SEPARATION_ZONE_TOP,
    )
    from .game_models import Ball, Paddle
except ImportError:
    from ai.reaction_time_metrics import integrate_with_game_state
    from game.game_config import (
        BRICK_COLS,
        BRICK_ROWS,
        MAX_LIVES,
        PADDLE_HEIGHT,
        PADDLE_WIDTH,
        SCREEN_WIDTH,
        SEPARATION_ZONE_BOTTOM,
        SEPARATION_ZONE_TOP,
    )
    from game.game_models import Ball, Paddle


def update_ai_logic(
    ai_player: AIPlayer,
    ball: Ball,
    paddle: Paddle,
    bricks: list,
    score: int,
    lives_left: int,
    game_start_time: float,
    frame_counter: int,
    training_mode: bool,
    settings_manager: Any,
    logger: Any,
) -> None:
    """
    Обновляет состояние AI и обрабатывает логику обучения.

    Args:
        ai_player: Объект AI игрока
        ball: Объект мяча
        paddle: Объект платформы
        bricks: Список кирпичей
        score: Текущий счет
        game_start_time: Время начала игры
        frame_counter: Счетчик кадров
        training_mode: Режим обучения
        settings_manager: Менеджер настроек
        logger: Логгер
    """
    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Вызываем update_game_state...")
    ai_player.update_game_state(
        ball, paddle, bricks, score, int(game_start_time)
    )
    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] update_game_state завершен")

    # КРИТИЧНО: Проверяем нарушение правила фиксации позиции
    # Теперь вместо перезапуска игры просто сбрасываем целевую позицию
    if (
        hasattr(ai_player, "separation_zone_tracker")
        and ai_player.separation_zone_tracker.game_restart_required
    ):
        # Нарушение правила - сбрасываем целевую позицию вместо перезапуска игры
        if not getattr(__import__("sys"), "frozen", False):
            print(
                f"[WARNING] Обнаружено нарушение правила фиксации позиции! Сбрасываем целевую позицию."
            )
        # Сбрасываем целевую позицию
        if hasattr(ai_player, "target_tracker"):
            ai_player.target_tracker.reset_target_position()
        elif hasattr(ai_player.separation_zone_tracker, "target_position_set"):
            ai_player.separation_zone_tracker.target_position_set = False
            ai_player.separation_zone_tracker.target_position = None
        # Сбрасываем флаг
        ai_player.separation_zone_tracker.game_restart_required = False

    # В режиме обучения обновляем статистику и управляем скоростью мяча
    if training_mode:
        # Обновляем статистику обучения
        total_bricks = (BRICK_ROWS * BRICK_COLS) - len(bricks)
        time_elapsed = time.time() - game_start_time
        lives_lost = MAX_LIVES - lives_left
        ai_player.update_training_stats(total_bricks, time_elapsed, lives_lost)


def _predict_landing_x(ai_player: AIPlayer, paddle: Paddle) -> Optional[float]:
    """
    Получает предсказанную точку падения мяча от trajectory predictor.

    Args:
        ai_player: Объект AI игрока
        paddle: Объект платформы

    Returns:
        Optional[float]: X-координата точки падения или None
    """
    if not hasattr(ai_player, "trajectory_predictor") or not hasattr(
        ai_player, "current_game_state"
    ):
        return None
    game_state = ai_player.current_game_state
    if game_state is None:
        return None
    try:
        intersection = (
            ai_player.trajectory_predictor.predict_paddle_intersection(
                game_state, paddle.rect.centery
            )
        )
        if intersection is not None:
            return intersection.x
    except Exception:
        _ai_loop_logger.debug(
            "predict_paddle_intersection failed, trying fallback"
        )
    try:
        fallback = ai_player._predict_exact_landing_position()
        if fallback is not None:
            return fallback
    except Exception:
        _ai_loop_logger.debug("_predict_exact_landing_position also failed")
    return None


def _get_bricks_count(ai_player: AIPlayer) -> int:
    """
    Получает количество оставшихся блоков из состояния игры.

    Args:
        ai_player: Объект AI игрока

    Returns:
        int: Количество блоков (по умолчанию 50)
    """
    try:
        if (
            hasattr(ai_player, "current_game_state")
            and ai_player.current_game_state is not None
            and hasattr(ai_player.current_game_state, "remaining_bricks")
        ):
            return len(ai_player.current_game_state.remaining_bricks)
    except Exception:
        _ai_loop_logger.debug("Failed to get bricks count from game state")
    return 50


def _log_pre_bounce_trajectory(
    ai_player: AIPlayer,
    ball: Ball,
    paddle: Paddle,
    landing_x: float,
    frame_counter: int,
) -> None:
    """Логирует предсказанную траекторию ДО отскока (для диагностики)."""
    try:
        if (
            not hasattr(ai_player, "trajectory_predictor")
            or ai_player.trajectory_predictor is None
        ):
            return
        if (
            not hasattr(ai_player, "current_game_state")
            or ai_player.current_game_state is None
        ):
            return
        gs = ai_player.current_game_state
        trajectory = ai_player.trajectory_predictor.get_optimized_trajectory(
            gs, 500
        )
        if not trajectory:
            return
        paddle_top = paddle.rect.top
        post_count = 0
        fifth_above = None
        for pt in trajectory:
            if pt.y < paddle_top:
                post_count += 1
                if post_count == 5:
                    fifth_above = pt
                    break
        if fifth_above is not None:
            _trajectory_debug_logger.warning(
                f"[TRAJECTORY DEBUG] ДО отскока кадр={frame_counter} | "
                f"мяч=({ball.rect.centerx},{ball.rect.centery}) vel=({ball.vel_x},{ball.vel_y}) | "
                f"landing_x={landing_x:.0f} | "
                f"5-я точка после отскока: ({fifth_above.x:.0f},{fifth_above.y:.0f})"
            )
        else:
            _trajectory_debug_logger.warning(
                f"[TRAJECTORY DEBUG] ДО отскока кадр={frame_counter} | НЕТ 5-й точки выше платформы"
            )
    except Exception:
        _ai_loop_logger.exception(
            "Unexpected error in _log_pre_bounce_trajectory"
        )


def initialize_ai_before_game_loop(
    ai_player: AIPlayer,
    ball: Ball,
    paddle: Paddle,
    bricks: list,
    score: int,
    game_start_time: float,
    logger: Any,
) -> None:
    """
    Инициализирует состояние AI перед входом в основной цикл игры.

    Args:
        ai_player: Объект AI игрока
        ball: Объект мяча
        paddle: Объект платформы
        bricks: Список кирпичей
        score: Текущий счет
        game_start_time: Время начала игры
        logger: Логгер
    """
    # КРИТИЧНО: Обновляем состояние игры для AI перед входом в основной цикл
    ai_player.update_game_state(
        ball, paddle, bricks, score, int(game_start_time)
    )
    # Логируем обновление состояния (только в файл, не в консоль)
    logger.debug(
        f"[AI DEBUG] Состояние игры обновлено для AI перед входом в цикл"
    )


def apply_paddle_movement(
    paddle: Paddle,
    movement: int,
    adjusted_speed: int,
) -> None:
    """
    Применяет движение платформы с учетом границ экрана.

    Args:
        paddle: Объект платформы
        movement: Направление движения (-1, 0, 1)
        adjusted_speed: Скорректированная скорость платформы
    """
    if movement != 0:
        # Применяем движение с адаптивной скоростью
        new_center_x = paddle.rect.centerx + movement * adjusted_speed
        paddle_half_width = PADDLE_WIDTH // 2
        min_center_x = paddle_half_width
        max_center_x = SCREEN_WIDTH - paddle_half_width
        paddle.rect.centerx = max(
            min_center_x, min(max_center_x, new_center_x)
        )
