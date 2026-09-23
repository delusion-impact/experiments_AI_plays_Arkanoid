"""
Модуль логики AI для PyGameBall.py (публичное API).

Содержит функцию движения платформы, оркестратор управления платформой
и ре-экспортирует все функции из ядра для обратной совместимости.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Tuple

if TYPE_CHECKING:
    from ai.ai_player import AIPlayer

from .game_config import (
    PADDLE_HEIGHT,
    PADDLE_WIDTH,
    SCREEN_WIDTH,
    SEPARATION_ZONE_BOTTOM,
    SEPARATION_ZONE_TOP,
)
from .game_loop_ai_core import (  # noqa: F401
    _get_bricks_count,
    _log_pre_bounce_trajectory,
    _predict_landing_x,
    _trajectory_debug_logger,
    apply_paddle_movement,
    initialize_ai_before_game_loop,
    update_ai_logic,
)
from .game_models import Ball, Paddle

# Ре-экспорт для game_loop_physics_orchestrator.py
from .game_loop_initialization import create_ai_player_system  # noqa: F401


def _init_retarget_state(ai_player: AIPlayer) -> None:
    """Инициализирует состояние ретаргетинга для подавления раскачки."""
    if not hasattr(ai_player, "_paddle_retarget_state"):
        ai_player._paddle_retarget_state = {
            "last_target_x": None,
            "last_target_frame": -60,
            "retarget_cooldown": 3,
            "large_change_threshold": 40,
        }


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

    try:
        ai_player.current_game_stats["total_moves"] += 1
    except (AttributeError, TypeError, KeyError):
        pass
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
        from ai.reaction_time_metrics import integrate_with_game_state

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
        _init_retarget_state(ai_player)
        rs = ai_player._paddle_retarget_state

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

        # ✅ Проверка снята: evaluator может ставить платформу прямо под
        # точку падения (offset=0) — это корректная стратегия для попадания
        # в центральный кирпич. При offset=0 _apply_bounce_angle вычислит
        # ближайший целочисленный вектор отскока, а не round(0)→нулевой vx.
        if optimized_x is not None:
            new_target = optimized_x
        else:
            new_target = formula_x

        new_target = max(half, min(SCREEN_WIDTH - half, new_target))

        # ⛔ ПОДАВЛЕНИЕ РАСКАЧКИ: ретаргетинг только если:
        #   1. Прошло достаточно кадров с последнего ретаргетинга, ИЛИ
        #   2. Цель изменилась более чем на large_change_threshold (крупный скачок)
        frames_since_last = frame_counter - rs["last_target_frame"]
        if rs["last_target_x"] is not None:
            target_delta = abs(new_target - rs["last_target_x"])
            if (
                frames_since_last < rs["retarget_cooldown"]
                and target_delta < rs["large_change_threshold"]
            ):
                new_target = rs["last_target_x"]

        rs["last_target_x"] = new_target
        rs["last_target_frame"] = frame_counter

        _trajectory_debug_logger.warning(
            f"[PADDLE TARGET] frame={frame_counter} "
            f"landing_x={landing_x:.0f} optimized_x={optimized_x if optimized_x is not None else 'N/A'} "
            f"formula_x={formula_x:.0f} target_x={new_target:.0f} "
            f"current_x={paddle.rect.centerx:.0f} "
            f"bricks={bricks_count}"
        )

        current_x = paddle.rect.centerx
        diff = new_target - current_x

        if abs(diff) <= 2:
            return 0, 0
        movement = 1 if diff > 0 else -1
        adjusted_speed = min(base_speed, abs(diff))
        return int(movement), int(adjusted_speed)

    return 0, int(base_speed)


def process_paddle_control(
    paddle: Paddle,
    training_mode: bool,
    ai_player: AIPlayer,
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
        movement, adjusted_speed = update_ai_paddle_movement(
            ai_player,
            ball,
            paddle,
            frame_counter,
            logger,
        )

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
