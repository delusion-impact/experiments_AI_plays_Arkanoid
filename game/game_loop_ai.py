"""
Модуль логики AI для PyGameBall.py.

Содержит функции для обновления состояния AI, управления платформой и обучения.
"""

from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, Any, Optional, Tuple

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

        # ⛔ ИСПРАВЛЕНИЕ: AI НЕ ИЗМЕНЯЕТ скорость мяча!
        # Скорость задаётся ТОЛЬКО через settings.json.
        # AI может только ПОНИЖАТЬ скорость при потере мяча (в game_loop_physics.py).
        # AI НЕ МОЖЕТ ПОВЫШАТЬ скорость — это вызывает:
        #   - превышение максимальной скорости из настроек
        #   - некорректную скорость в конце игры (7-3=4, а не 3)
        #   - фризы при частых повышениях/понижениях
        # Полностью удалено: every-60-frame speed increase block.


def update_ai_paddle_movement(
    ai_player: AIPlayer,
    ball: Ball,
    paddle: Paddle,
    frame_counter: int,
    logger: Any,
) -> Tuple[int, int]:
    """
    Обновляет движение платформы на основе логики AI.

    Args:
        ai_player: Объект AI игрока
        ball: Объект мяча
        paddle: Объект платформы
        frame_counter: Счетчик кадров
        logger: Логгер

    Returns:
        Tuple: (movement, adjusted_speed)
        movement: Направление движения (-1, 0, 1)
        adjusted_speed: Скорректированная скорость платформы
    """
    # Скорость платформы = скорость мяча × динамический множитель
    # Множитель ИИ адаптируется под скорость: чем быстрее мяч, тем агрессивнее множитель
    ball_speed = ball.get_speed()
    # ✅ МГНОВЕННАЯ СКОРОСТЬ ПЛАТФОРМЫ: множитель 200+ даёт скорость
    # >2000px/кадр, что позволяет пересечь весь экран (800px) за 1 кадр.
    # Любая цель достигается за 1 кадр, ограничение только clamp к границам.
    dynamic_multiplier = 200.0
    paddle_speed_multiplier = ai_player.get_optimal_paddle_speed_multiplier()
    base_speed = int(ball_speed * dynamic_multiplier * paddle_speed_multiplier)

    # Z2: предсказание точки падения + прицеливание в блоки
    # Платформа двигается ТОЛЬКО когда мяч (а) выше платформы и (б) движется вниз
    should_move = ball.vel_y > 0 and ball.rect.bottom <= paddle.rect.top

    # ИНТЕГРАЦИЯ С ТРЕКЕРОМ ВРЕМЕНИ РЕАКЦИИ
    if (
        hasattr(ai_player, "reaction_time_tracker")
        and ai_player.reaction_time_tracker is not None
    ):
        integrate_with_game_state(
            tracker=ai_player.reaction_time_tracker,
            ball=ball,
            paddle=paddle,
            separation_zone_top=SEPARATION_ZONE_TOP,
            separation_zone_bottom=SEPARATION_ZONE_BOTTOM,
            frame_number=frame_counter,
            paddle_moving=should_move,
            target_position_set=should_move,
        )

    if should_move:
        # Получаем предсказанную точку падения через trajectory predictor
        landing_x = _predict_landing_x(ai_player, paddle)
        if landing_x is None:
            landing_x = ball.rect.centerx

        # ДИАГНОСТИКА: предсказанная траектория ДО отскока
        _log_pre_bounce_trajectory(
            ai_player, ball, paddle, landing_x, frame_counter
        )

        # ОПТИМИЗАЦИЯ: перебор позиций платформы для попадания в блоки
        from ai.game_state import Point as GSPoint
        from ai.trajectory.ball_simulation import BALL_RADIUS
        from ai.trajectory.trajectory_evaluation import TrajectoryEvaluator

        half = PADDLE_WIDTH // 2
        paddle_top_y = paddle.rect.centery - PADDLE_HEIGHT // 2 - BALL_RADIUS
        inter_pt = GSPoint(landing_x, paddle_top_y)

        evaluator = TrajectoryEvaluator(
            screen_width=SCREEN_WIDTH, paddle_half=half
        )
        learning_system = getattr(ai_player, "learning_system", None)
        if learning_system is not None:
            try:
                learning_system = learning_system.learning_system
            except Exception:
                learning_system = None
        optimized_x = evaluator.find_optimal_bounce_position(
            inter_pt,
            ai_player.current_game_state,
            ai_player.trajectory_predictor,
            learning_system=learning_system,
            ball_vel_x=ball.vel_x,
            paddle_top_y=paddle_top_y,
        )
        # Fallback: статическая формула
        bricks_count = _get_bricks_count(ai_player)
        offset_px = min(35, max(15, int(15 + (50 - bricks_count) * 0.4)))
        if ball.vel_x >= 0:
            formula_x = landing_x - offset_px
        else:
            formula_x = landing_x + offset_px

        # Проверка: evaluator должен давать осмысленный сдвиг относительно
        # точки падения, а не ставить платформу прямо под мяч.
        if optimized_x is not None:
            eval_offset = optimized_x - landing_x

            if abs(eval_offset) < 4:
                _trajectory_debug_logger.warning(
                    f"[EVALUATOR REJECTED] frame={frame_counter} "
                    f"landing_x={landing_x:.0f} evaluator={optimized_x:.0f} "
                    f"— too close (%.0f < 4), using formula" % abs(eval_offset)
                )
                optimized_x = None

        if optimized_x is not None:
            target_x = optimized_x
        else:
            target_x = formula_x

        target_x = max(half, min(SCREEN_WIDTH - half, target_x))

        current_x = paddle.rect.centerx
        diff = target_x - current_x

        if abs(diff) <= 2:
            return 0, 0
        movement = 1 if diff > 0 else -1
        adjusted_speed = min(base_speed, abs(diff))
        return movement, adjusted_speed

    return 0, base_speed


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


def process_paddle_control(
    paddle: Paddle,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    ball: Ball,
    frame_counter: int,
    logger: Any,
) -> None:
    """
    Обрабатывает управление платформой через AI.

    Args:
        paddle: Объект платформы
        training_mode: Режим обучения (всегда True)
        ai_player: Объект AI игрока
        ball: Объект мяча
        frame_counter: Счетчик кадров
        logger: Логгер
    """
    if training_mode and ai_player is not None:
        # Обновляем движение платформы используя модуль game_loop_ai
        movement, adjusted_speed = update_ai_paddle_movement(
            ai_player,
            ball,
            paddle,
            frame_counter,
            logger,
        )

        # Применяем движение платформы используя модуль game_loop_ai
        apply_paddle_movement(paddle, movement, adjusted_speed)
    else:
        # КРИТИЧНО: В этой игре всегда используется режим обучения (training_mode=True)
        # Если мы попали сюда, это ошибка конфигурации
        if not training_mode:
            raise RuntimeError(
                "Игра работает только в режиме обучения (training_mode=True)"
            )
        if ai_player is None:
            raise RuntimeError(
                "ai_player должен быть создан в режиме обучения"
            )
