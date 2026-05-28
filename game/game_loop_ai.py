"""
Модуль логики AI для PyGameBall.py.

Содержит функции для обновления состояния AI, управления платформой и обучения.
"""

import time
import pygame  # pyright: ignore[reportMissingImports]
from typing import Tuple, Optional, Any

try:
    from .game_config import (
        BRICK_ROWS,
        BRICK_COLS,
        FPS,
        MAX_LIVES,
        PADDLE_WIDTH,
        SCREEN_WIDTH,
        SEPARATION_ZONE_BOTTOM,
        SEPARATION_ZONE_TOP,
        BALL_SPEED_MAX,
    )
    from .game_models import Ball, Paddle
    from ai.ai_player import AIPlayer
    from ai.reaction_time_metrics import integrate_with_game_state
except ImportError:
    from game.game_config import (
        BRICK_ROWS,
        BRICK_COLS,
        FPS,
        MAX_LIVES,
        PADDLE_WIDTH,
        SCREEN_WIDTH,
        SEPARATION_ZONE_BOTTOM,
        SEPARATION_ZONE_TOP,
        BALL_SPEED_MAX,
    )
    from game.game_models import Ball, Paddle
    from ai.ai_player import AIPlayer
    from ai.reaction_time_metrics import integrate_with_game_state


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
    _t0 = time.time()
    ai_player.update_game_state(ball, paddle, bricks, score, int(game_start_time))
    _ugs_ms = (time.time() - _t0) * 1000
    if _ugs_ms > 50:
        print(f"[TIMING] frame {frame_counter}: update_game_state SLOW {_ugs_ms:.1f}ms")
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
    import time as _time
    # Скорость платформы = скорость мяча × динамический множитель
    # Множитель ИИ адаптируется под скорость: чем быстрее мяч, тем агрессивнее множитель
    ball_speed = ball.get_speed()
    if ball_speed >= 25:
        dynamic_multiplier = 15.0
    elif ball_speed >= 15:
        dynamic_multiplier = 10.0
    else:
        dynamic_multiplier = 5.0
    _timing_parts = []
    _t0 = _time.time()
    paddle_speed_multiplier = ai_player.get_optimal_paddle_speed_multiplier()
    _timing_parts.append(f"get_mult={(_time.time()-_t0)*1000:.1f}")
    _t0 = _time.time()
    base_speed = max(35, int(ball_speed * dynamic_multiplier * paddle_speed_multiplier))

    # КРИТИЧНО: При малом количестве блоков увеличиваем скорость платформы
    # Но ограничиваем разумными пределами (35-60)
    # Примечание: bricks передается через update_ai_logic, но здесь не используется
    # bricks_remaining будет вычисляться в вызывающем коде

    # КРИТИЧНО: Платформа начинает движение когда мяч в зоне разделения
    # Правила работы:
    # 1. Мяч улетает (вверх) - платформа стоит на месте
    # 2. Мяч в зоне кубиков (выше зоны разделения) - платформа стоит на месте
    # 3. Мяч падает вниз и вошел в зону разделения - платформа начинает движение к точке падения
    # 4. Если целевая позиция уже установлена - платформа продолжает движение к ней,
    #    даже если мяч временно не в зоне разделения (например, близко к платформе)
    # Мяч движется вниз (ball.vel_y > 0)
    ball_in_separation_zone = (
        SEPARATION_ZONE_TOP <= ball.rect.centery <= SEPARATION_ZONE_BOTTOM
        and ball.vel_y > 0  # Мяч движется вниз
    )

    # Проверяем, установлена ли целевая позиция
    target_position_set = (
        hasattr(ai_player, "separation_zone_tracker")
        and hasattr(ai_player.separation_zone_tracker, "target_position_set")
        and ai_player.separation_zone_tracker.target_position_set
    )

    # Проверяем, что мяч не потерян (не ниже платформы)
    ball_not_lost = ball.rect.bottom <= paddle.rect.top

    # Начинаем движение когда мяч в зоне разделения ИЛИ если целевая позиция уже установлена
    # (это позволяет платформе завершить движение к цели, даже если мяч близко к платформе)
    # НО только если мяч не потерян
    should_move = (ball_in_separation_zone or target_position_set) and ball_not_lost

    # Инициализируем movement и adjusted_speed
    movement = 0
    adjusted_speed = base_speed

    # КРИТИЧНО: Логируем для диагностики проблем с движением (только в файл, не в консоль)
    if should_move and pygame.time.get_ticks() % 1000 < 16:  # Каждые ~1 секунду
        logger.debug(
            f"[PADDLE MOVEMENT DEBUG] ball_in_separation_zone={ball_in_separation_zone}, "
            f"target_position_set={target_position_set}, ball_not_lost={ball_not_lost}, "
            f"ball_y={ball.rect.centery:.1f}, paddle_x={paddle.rect.centerx:.1f}"
        )

    if should_move:
        # Используем AI систему для автоматического управления
        _t0 = _time.time()
        movement = ai_player.move_paddle_towards(paddle.rect.centerx, int(base_speed))
        _timing_parts.append(f"move={(_time.time()-_t0)*1000:.1f}")
        _t0 = _time.time()

        # КРИТИЧНО: Логируем результат движения для диагностики (только в файл, не в консоль)
        if (
            movement == 0
            and target_position_set
            and pygame.time.get_ticks() % 1000 < 16
        ):
            target_pos = (
                ai_player.separation_zone_tracker.target_position
                if hasattr(ai_player, "separation_zone_tracker")
                else None
            )
            distance = (
                abs(paddle.rect.centerx - target_pos) if target_pos is not None else 0
            )
            logger.debug(
                f"[PADDLE MOVEMENT DEBUG] movement=0, но target_position_set=True! "
                f"paddle_x={paddle.rect.centerx:.1f}, target_pos={target_pos}, distance={distance:.1f}"
            )
        # Получаем скорректированную скорость от AI (с учетом адаптации)
        adjusted_speed = ai_player.get_adjusted_paddle_speed(int(base_speed))
        _timing_parts.append(f"adjust={(_time.time()-_t0)*1000:.1f}")
        _t0 = _time.time()

        # КРИТИЧНО: Используем адаптивную скорость для предотвращения перескакивания через цель
        # Получаем целевую позицию от AI
        target_pos = (
            ai_player.separation_zone_tracker.target_position
            if hasattr(ai_player, "separation_zone_tracker")
            else None
        )
        if target_pos is not None:
            distance_to_target = abs(paddle.rect.centerx - target_pos)
            # ✅ ИСПРАВЛЕНИЕ ОСЦИЛЛЯЦИИ: deadband 2px только когда мяч уже близко к платформе
            # (time_to_paddle < 3 кадров). Если мяч далеко — платформа должна продолжать
            # движение к цели, иначе при изменении траектории мяча она проигнорирует мяч.
            ball_y = ball.rect.centery
            paddle_top = paddle.rect.top
            dist_y = paddle_top - ball_y if ball_y < paddle_top else 0
            time_to_paddle = dist_y / ball.vel_y if ball.vel_y > 0 and dist_y > 0 else 999
            if distance_to_target <= 2 and time_to_paddle < 3:
                movement = 0
                adjusted_speed = 0
            elif distance_to_target < adjusted_speed:
                # Двигаемся только на расстояние до цели, не больше
                adjusted_speed = max(1, int(distance_to_target))

    # ИНТЕГРАЦИЯ С ТРЕКЕРОМ ВРЕМЕНИ РЕАКЦИИ
    # Обновляем трекер времени реакции платформы ПОСЛЕ вычисления движения
    # ВАЖНО: Вызываем всегда, не только когда should_move=True,
    # чтобы отслеживать вход мяча в зону разделения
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
            paddle_moving=(
                movement != 0 if should_move else False
            ),  # Правильно вычисляем движение платформы
            target_position_set=target_position_set,
        )
        _timing_parts.append(f"integ={(_time.time()-_t0)*1000:.1f}")

    _total_ms = sum(float(p.split("=")[1]) for p in _timing_parts)
    if _total_ms > 100:
        print(f"[TIMING] update_ai_paddle_movement: {' '.join(_timing_parts)} total={_total_ms:.1f}ms")

    if should_move:
        # Если мяч не в зоне разделения - платформа остается на месте (movement = 0)
        return movement, adjusted_speed
    else:
        return 0, base_speed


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
    ai_player.update_game_state(ball, paddle, bricks, score, int(game_start_time))
    # Логируем обновление состояния (только в файл, не в консоль)
    logger.debug(f"[AI DEBUG] Состояние игры обновлено для AI перед входом в цикл")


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
        paddle.rect.centerx = max(min_center_x, min(max_center_x, new_center_x))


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
            raise RuntimeError("ai_player должен быть создан в режиме обучения")
