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

# Ре-экспорт для game_loop_physics_orchestrator.py
from .game_loop_initialization import create_ai_player_system  # noqa: F401
from .game_models import Ball, Paddle


def _init_retarget_state(ai_player: AIPlayer) -> None:
    """Инициализирует состояние ретаргетинга для подавления раскачки."""
    if not hasattr(ai_player, "_paddle_retarget_state"):
        ai_player._paddle_retarget_state = {
            "last_target_x": None,
            "last_target_frame": -60,
            "retarget_cooldown": 3,
            "large_change_threshold": 40,
        }


def _run_loop_prevention(ai_player: AIPlayer, logger: Any) -> None:
    """Запускает детекторы антизацикливания AI-игрока."""
    detector = getattr(ai_player, "_change_strategy_if_looping", None)
    if detector is None:
        return
    try:
        detector()
    except Exception as error:  # noqa: BLE001
        logger.debug(
            f"[LOOP PREVENTION] Ошибка детектора зацикливания: {error}"
        )


def _track_loop_history(
    ai_player: AIPlayer, movement: int, current_x: int, target_x: float
) -> None:
    """Передаёт текущий кадр в историю детекторов антизацикливания."""
    tracker = getattr(ai_player, "_update_loop_tracking", None)
    if tracker is None:
        return
    try:
        tracker(int(movement), int(current_x), int(target_x))
    except Exception:  # noqa: BLE001
        pass


# Кадров до касания платформы, когда цель фиксируется на точке приземления.
# Платформа имеет скорость >2000px/кадр (телепорт), поэтому за это время она
# гарантированно успевает встать под мяч. Раньше антизацикливание подменяло
# цель на всём подлёте и уводило платформу на ~100px в сторону → промах.
FINAL_APPROACH_FRAMES: int = 25
# Дополнительный запас по расстоянию для медленного мяча с малым vel_y.
FINAL_APPROACH_GAP_PX: int = 60


def _is_final_approach(ball: Ball, paddle: Paddle) -> bool:
    """True, если мяч вот-вот коснётся платформы.

    В этой фазе платформу надо ставить точно под мяч.
    """
    if ball.vel_y <= 0:
        return False
    gap = paddle.rect.top - ball.rect.bottom
    if gap <= FINAL_APPROACH_GAP_PX:
        return True
    frames_to_paddle = gap / ball.vel_y
    return frames_to_paddle <= FINAL_APPROACH_FRAMES


def _apply_loop_exit_target(
    ai_player: AIPlayer,
    target_x: int,
    ball: Ball | None = None,
    paddle: Paddle | None = None,
) -> int:
    """Подменяет цель аварийным выходом из зацикливания, если он активен.

    ВАЖНО: вызывается ТОЛЬКО когда evaluator не дал прицела в блоки
    (см. update_ai_paddle_movement). Если есть рассчитанная точка отскока в
    блок, подмена недопустима: она уводит платформу с позиции, подобранной
    по «зелёным векторам», и мяч улетает мимо блоков.

    На финальном подлёте мяча антизацикливание также НЕ перекрывает точку
    приземления: иначе платформа смещается в сторону и не успевает вернуться.
    """
    loop = getattr(ai_player, "loop_prevention_system", None)
    if not isinstance(loop, dict):
        return target_x

    # Подтверждённый цикл без сбитых блоков важнее финального подлёта: иначе
    # вся фаза спуска (которая и есть «финальный подлёт») снова ставит
    # платформу в точку цикла, и петля не рвётся.
    confirmed_loop = bool(loop.get("_bounce_without_brick_detected"))

    if ball is not None and paddle is not None:
        if _is_final_approach(ball, paddle) and not confirmed_loop:
            return target_x

    if (
        loop.get("emergency_loop_exit")
        and loop.get("emergency_target_position") is not None
    ):
        return int(loop["emergency_target_position"])

    offset = loop.get("loop_exit_offset", 0)
    if offset and loop.get("loop_exit_cooldown", 0) > 0:
        return int(target_x + offset)

    return target_x


def _apply_retarget_suppression(
    new_target: float,
    has_aim: bool,
    rs: dict,
    frame_counter: int,
) -> tuple[int, bool]:
    """Сглаживает раскачку платформы, но НЕ подавляет прицел в блоки.

    Прицел из TrajectoryEvaluator (`has_aim=True`, «зелёные векторы») —
    источник истины: его нельзя заменять старым значением, иначе цель
    залипает и платформа уходит с точки попадания в блок.

    Для формулы-фолбэка подавление действует, но обновление
    ``last_target_frame`` происходит только при принятии цели. Иначе
    ``frames_since_last`` всегда 0, кулдаун никогда не истекает и цель
    залипает навсегда.

    Returns:
        (target, accepted)
    """
    if has_aim or rs.get("last_target_x") is None:
        return int(new_target), True

    frames_since_last = frame_counter - rs["last_target_frame"]
    target_delta = abs(new_target - rs["last_target_x"])
    if (
        frames_since_last < rs["retarget_cooldown"]
        and target_delta < rs["large_change_threshold"]
    ):
        return int(rs["last_target_x"]), False
    return int(new_target), True


def _tick_emergency_exit(
    ai_player: AIPlayer, paddle: Paddle, ball: Ball | None = None
) -> None:
    """Отсчитывает удержание аварийного выхода и снимает его по завершении."""
    loop = getattr(ai_player, "loop_prevention_system", None)
    if not isinstance(loop, dict) or not loop.get("emergency_loop_exit"):
        return

    # На финальном подлёте цель принудительно ставится под мяч, поэтому
    # аварийное удержание снимаем, чтобы оно не «залипало». НО при
    # подтверждённом цикле без блоков удержание не снимаем — иначе петля
    # снова встанет в ту же точку.
    confirmed_loop = bool(loop.get("_bounce_without_brick_detected"))
    if (
        ball is not None
        and _is_final_approach(ball, paddle)
        and not confirmed_loop
    ):
        loop["emergency_loop_exit"] = False
        loop["emergency_target_position"] = None
        return

    target = loop.get("emergency_target_position")
    if target is None:
        loop["emergency_loop_exit"] = False
        return

    hold = int(loop.get("emergency_hold_frames", 120)) - 1
    loop["emergency_hold_frames"] = hold

    ball_passed = False
    game_state = getattr(ai_player, "current_game_state", None)
    if game_state is not None:
        ball_passed = game_state.ball_position.y > game_state.paddle_position.y

    if hold <= 0 or ball_passed:
        loop["emergency_loop_exit"] = False
        loop["emergency_target_position"] = None
        exit_count = int(loop.get("emergency_exit_count", 0)) + 1
        loop["emergency_exit_count"] = exit_count
        loop["emergency_hold_frames"] = min(120 + exit_count * 60, 300)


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

    # ✅ АНТИ-ЛУП: детекторы зацикливания работают каждый кадр,
    # а не только в ветке движения ракетки.
    _run_loop_prevention(ai_player, logger)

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
        from ai.trajectory.brick_utils import bricks_signature
        from ai.trajectory.trajectory_evaluation import TrajectoryEvaluator

        half = PADDLE_WIDTH // 2
        paddle_top_y = paddle.rect.centery - PADDLE_HEIGHT // 2 - BALL_RADIUS
        inter_pt = GSPoint(landing_x, paddle_top_y)

        # ✅ Кэш прицела: brute-force перебор 11 позиций с полной симуляцией
        # траектории — самая дорогая часть кадра. Его результат зависит только
        # от точки падения, раскладки блоков, скорости мяча и знака vel_x,
        # поэтому при неизменных входах (мяч летит по той же траектории) он
        # пересчитывается РОВНО один раз. Это выравнивает время кадра между
        # полётом вниз и вверх и убирает «рывки» визуальной скорости мяча.
        gs = ai_player.current_game_state
        _aim_cache = getattr(ai_player, "_aim_cache", None)
        if _aim_cache is None:
            _aim_cache = {}
            ai_player._aim_cache = _aim_cache
        _aim_key = (
            round(landing_x),
            round(paddle_top_y),
            bricks_signature(getattr(gs, "remaining_bricks", None)),
            getattr(gs, "ball_speed", 0),
            ball.vel_x,
        )
        if _aim_key in _aim_cache:
            optimized_x, last_aim_hits = _aim_cache[_aim_key]
        else:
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
                gs,
                ai_player.trajectory_predictor,
                learning_system=learning_system,
                ball_vel_x=ball.vel_x,
                paddle_top_y=paddle_top_y,
            )
            last_aim_hits = int(getattr(evaluator, "last_aim_hits", 0))
            # Ограничиваем кэш, чтобы не расти бесконечно за матч.
            if len(_aim_cache) > 64:
                _aim_cache.clear()
            _aim_cache[_aim_key] = (optimized_x, last_aim_hits)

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
        # has_aim = прицел реально попадает в блок (см. last_aim_hits).
        has_aim = bool(last_aim_hits)
        if optimized_x is not None:
            new_target = optimized_x
        else:
            new_target = formula_x

        new_target = max(half, min(SCREEN_WIDTH - half, new_target))

        # ⛔ ПОДАВЛЕНИЕ РАСКАЧКИ: сглаживает только формулу-фолбэк.
        # Прицел в блоки (has_aim) НЕ подавляется — иначе цель залипает и
        # платформа уходит с подобранной точки попадания в блок.
        new_target, accepted = _apply_retarget_suppression(
            new_target, has_aim, rs, frame_counter
        )

        # ✅ АНТИ-ЛУП: подмена цели допустима ТОЛЬКО когда нет прицела в блоки.
        # Если evaluator рассчитал точку отскока в блок, подмена уводит
        # платформу с неё → мяч летит мимо блоков.
        # ИСКЛЮЧЕНИЕ: подтверждённый цикл без сбитых блоков
        # (_bounce_without_brick) — прицел ошибочно считается продуктивным
        # (has_aim=True), но мяч раз за разом возвращается в ту же точку.
        # Здесь подмена обязательна.
        confirmed_bounce_loop = bool(
            getattr(ai_player, "loop_prevention_system", {}).get(
                "_bounce_without_brick_detected", False
            )
        )
        if not has_aim or confirmed_bounce_loop:
            new_target = _apply_loop_exit_target(
                ai_player, int(new_target), ball, paddle
            )
        new_target = int(max(half, min(SCREEN_WIDTH - half, new_target)))

        if accepted:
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
            _track_loop_history(ai_player, 0, current_x, new_target)
            _tick_emergency_exit(ai_player, paddle, ball)
            return 0, 0
        movement = 1 if diff > 0 else -1
        adjusted_speed = min(base_speed, abs(diff))
        _track_loop_history(ai_player, movement, current_x, new_target)
        _tick_emergency_exit(ai_player, paddle, ball)
        return int(movement), int(adjusted_speed)

    # Ракетка стоит — всё равно ведём историю для детекторов зацикливания.
    _track_loop_history(ai_player, 0, paddle.rect.centerx, paddle.rect.centerx)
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
