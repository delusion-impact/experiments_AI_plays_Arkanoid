"""
Столкновения с платформой и реакции (отскок/залипание) в отдельном модуле,
выделенном из game_loop_physics.py.
"""

import logging
import random
import sys
from typing import Any, Optional, Tuple

try:
    from ai.ai_player import AIPlayer

    from .game_config import (
        BALL_SIZE,
        PADDLE_ZONE_CENTER_K,
        PADDLE_ZONE_OUTER_K,
        SCREEN_WIDTH,
    )
    from .game_models import Ball, Paddle
except ImportError:
    from ai.ai_player import AIPlayer
    from game.game_config import (
        BALL_SIZE,
        PADDLE_ZONE_CENTER_K,
        PADDLE_ZONE_OUTER_K,
        SCREEN_WIDTH,
    )
    from game.game_models import Ball, Paddle

# Модульные логгеры — создаются один раз, используются во всех функциях
_bounce_logger = logging.getLogger("bounce_debug")
_reaction_logger = logging.getLogger("reaction_debug")
_magic_offset_logger = logging.getLogger("magic_offset_debug")
_trajectory_logger = logging.getLogger("trajectory_debug")


def check_paddle_collisions(
    ball: Ball,
    paddle: Paddle,
    frame_counter: int,
    game_started: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
) -> Tuple[bool, bool, bool]:
    """
    Returns:
        Tuple: (ball_hits_paddle_top, ball_hits_paddle_side, ball_stuck)
    """
    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Проверяем столкновения с платформой...")

    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Вычисляем ball_hits_paddle_top...")
    try:
        # ✅ ИСПРАВЛЕНИЕ: Проверяем just_bounced, но НЕ блокируем обнаружение столкновения
        # Pre-bounce УДАЛЁН, так что just_bounced теперь устанавливается ТОЛЬКО
        # в handle_paddle_top_bounce. Защита от двойного отскока на 2 кадра.
        just_bounced = getattr(ball, "_just_bounced", False)
        bounce_frame = getattr(ball, "_bounce_frame", -1)

        # ✅ Вычисляем предыдущую позицию мяча ДО ball.update()
        prev_ball_bottom = ball.rect.bottom - ball.vel_y
        prev_ball_top = ball.rect.top - ball.vel_y

        # ✅ Проверка на туннелирование: мяч пересёк границу платформы за этот кадр
        crossed_paddle_this_frame = (
            ball.vel_y > 0
            and prev_ball_bottom <= paddle.rect.top <= ball.rect.bottom
        )

        # ✅ Sub-stepping: при скорости > 16px/кадр делим траекторию на шаги
        # и проверяем каждый шаг на пересечение с платформой.
        # Это гарантирует обнаружение касания платформы на любой скорости.
        if (
            not crossed_paddle_this_frame
            and ball.vel_y > 0
            and abs(ball.vel_y) > BALL_SIZE // 2
        ):
            step_px = BALL_SIZE // 2
            total_dy = ball.vel_y
            steps = max(1, (abs(total_dy) + step_px - 1) // step_px)
            for step in range(1, steps):
                t = step / steps
                test_cy = ball.rect.centery - total_dy + int(total_dy * t)
                test_top = test_cy - BALL_SIZE // 2
                test_step_prev_bottom = test_top + BALL_SIZE
                test_step_curr_bottom = test_top + BALL_SIZE
                prev_step_cy = (
                    ball.rect.centery
                    - total_dy
                    + int(total_dy * (step - 1) / steps)
                )
                prev_step_bottom = prev_step_cy - BALL_SIZE // 2 + BALL_SIZE
                if (
                    prev_step_bottom
                    <= paddle.rect.top
                    <= test_step_curr_bottom
                ):
                    crossed_paddle_this_frame = True
                    break

        # ✅ ИСПРАВЛЕНИЕ БАГА: tolerance убран из детекции столкновения!
        # Мяч может отскочить ТОЛЬКО находясь непосредственно над платформой
        # (ball.rect.centerx в пределах [paddle.rect.left, paddle.rect.right]).
        # Ранее tolerance=75px позволял мячу отскакивать от "воздуха" за краем
        # платформы — это было некорректно (магические значения 68, 81, 79, 77).
        # У краёв экрана даём запас в половину радиуса мяча (BALL_SIZE // 2 = 8px),
        # чтобы мяч, частично свисающий за край платформы, всё же отскакивал.
        ball_near_paddle_vertically = (
            ball.rect.bottom >= paddle.rect.top - abs(ball.vel_y)
            and (
                ball.rect.bottom <= paddle.rect.top + abs(ball.vel_y)
                or crossed_paddle_this_frame
            )
        )

        # Коррекция для краёв экрана — половина радиуса мяча
        edge_tolerance = BALL_SIZE // 2  # =8px

        ball_hits_paddle_top = (
            ball.vel_y > 0
            and (
                paddle.rect.left - edge_tolerance
                <= ball.rect.centerx
                <= paddle.rect.right + edge_tolerance
            )
            and ball_near_paddle_vertically
            and prev_ball_bottom <= paddle.rect.top
        )

        # ✅ Если мяч только что отскочил - игнорируем повторное столкновение
        if just_bounced and (
            bounce_frame == frame_counter or bounce_frame == frame_counter - 1
        ):
            ball_hits_paddle_top = False

        # ✅ Логируем ТОЛЬКО при обнаружении столкновения
        if ball_hits_paddle_top:
            _bounce_logger.debug(
                f"[BOUNCE DETECTED] frame={frame_counter} "
                f"ball_center=({ball.rect.centerx},{ball.rect.centery}) "
                f"ball_bottom={ball.rect.bottom:.0f} paddle_top={paddle.rect.top:.0f} "
                f"vel=({ball.vel_x},{ball.vel_y})"
            )
        if frame_counter <= 3:
            logger.debug(
                f"[AI DEBUG] ball_hits_paddle_top={ball_hits_paddle_top}"
            )
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка в вычислении ball_hits_paddle_top: {e}")
            import traceback

            traceback.print_exc()
        raise

    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Вычисляем ball_hits_paddle_side...")
    try:
        ball_hits_paddle_side = (
            ball.rect.colliderect(paddle.rect)
            and ball.vel_y > 0
            and not ball_hits_paddle_top
            and (
                (
                    ball.rect.right >= paddle.rect.left
                    and ball.rect.right <= paddle.rect.left + 10
                    and ball.rect.centerx < paddle.rect.left
                )
                or (
                    ball.rect.left <= paddle.rect.right
                    and ball.rect.left >= paddle.rect.right - 10
                    and ball.rect.centerx > paddle.rect.right
                )
                or (
                    ball.rect.bottom < paddle.rect.top
                    and (
                        ball.rect.centerx < paddle.rect.left
                        or ball.rect.centerx > paddle.rect.right
                    )
                )
            )
        )
        if frame_counter <= 3:
            logger.debug(
                f"[AI DEBUG] ball_hits_paddle_side={ball_hits_paddle_side}"
            )
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка в вычислении ball_hits_paddle_side: {e}")
            import traceback

            traceback.print_exc()
        raise

    if frame_counter <= 3:
        logger.debug(
            f"[AI DEBUG] ball_hits_paddle_side={ball_hits_paddle_side}, ball_hits_paddle_top={ball_hits_paddle_top}"
        )

    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Проверяем прилипание мяча...")
    try:
        ball_stuck = (
            ball.rect.colliderect(paddle.rect)
            and ball.vel_y == 0
            and not ball_hits_paddle_top
            and game_started
        )
        if frame_counter <= 3:
            logger.debug(f"[AI DEBUG] ball_stuck={ball_stuck}")
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка в вычислении ball_stuck: {e}")
            import traceback

            traceback.print_exc()
        ball_stuck = False

    return ball_hits_paddle_top, ball_hits_paddle_side, ball_stuck


def handle_paddle_top_bounce(
    ball: Ball,
    paddle: Paddle,
    frame_counter: int,
    ai_player: Optional[AIPlayer],
    logger: Any,
    bricks: list,
) -> None:
    # ✅ ИСПРАВЛЕНИЕ: СНАЧАЛА регистрируем перехват ПОКА мяч еще касается платформы!
    _reaction_logger.debug(
        f"[GAME PHYSICS] 🏓 ПОПАЛИ В ПЛАТФОРМУ! Успешный отскок мяча!"
    )
    _reaction_logger.debug(
        f"[GAME PHYSICS] Checking: ai_player={ai_player is not None}, hasattr={hasattr(ai_player, 'reaction_time_tracker') if ai_player else False}, is_not_none={ai_player.reaction_time_tracker is not None if ai_player else False}"
    )

    if (
        ai_player is not None
        and hasattr(ai_player, "reaction_time_tracker")
        and ai_player.reaction_time_tracker is not None
    ):
        _reaction_logger.debug(
            f"[GAME PHYSICS] ✅ ВСЕ УСЛОВИЯ ПРОЙДЕНЫ! ВЫЗЫВАЕМ on_ball_intercepted(True)!"
        )

        # Сначала регистрируем успешный перехват мяча
        ai_player.reaction_time_tracker.on_ball_intercepted(success=True)
        # Только после этого сбрасываем состояние для следующего цикла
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

    paddle_center = paddle.rect.centerx
    ball_center = ball.rect.centerx
    offset_px = ball_center - paddle_center

    # ✅ ИСПРАВЛЕНИЕ: Удалено магическое число 7 которое обрезало зону на 1 пиксель
    # Теперь зона детекта полная, симметричная и соответствует реальной ширине платформы
    max_offset_px = paddle.rect.width // 2
    offset_px = max(-max_offset_px, min(max_offset_px, offset_px))

    offset = offset_px / (paddle.rect.width / 2)
    offset = max(-0.88, min(0.88, offset))

    # ✅ ДИАГНОСТИКА: Логирование магических значений offset
    abs_offset_px = abs(offset_px)

    # ✅ ДИАГНОСТИКА: Проверка, что offset не превышает границ платформы
    # (после исправления бага с tolerance магические значения 68, 81, 79, 77 недостижимы)
    ball_speed = ball.get_speed()
    ball_distance_per_frame = abs(ball.vel_y)

    if abs_offset_px > paddle.rect.width // 2:
        _magic_offset_logger.critical(
            f"🔴 НЕКОРРЕКТНЫЙ OFFSET! offset_px={offset_px:.1f}px > "
            f"max_allowed={paddle.rect.width // 2}px "
            f"(ball_center={ball_center:.1f}, paddle_center={paddle_center:.1f})"
        )

    # ✅ Логируем критический случай когда скорость мяча больше половины ширины платформы
    if ball_distance_per_frame >= paddle.rect.width // 2:
        _magic_offset_logger.critical(
            f"⚠️ КРИТИЧЕСКАЯ СИТУАЦИЯ! Скорость мяча ({ball_distance_per_frame}px) "
            f"РАВНА ИЛИ БОЛЬШЕ половины ширины платформы ({paddle.rect.width // 2}px)! "
            f"Мяч пролетает всю зону детекта за ОДИН КАДР! Это гарантированная потеря мяча!"
        )

    if ai_player is not None:
        try:
            predicted_landing_x = None
            if (
                hasattr(ai_player, "trajectory_predictor")
                and hasattr(ai_player, "current_game_state")
                and ai_player.current_game_state is not None
            ):
                try:
                    intersection_point = ai_player.trajectory_predictor.predict_paddle_intersection(
                        ai_player.current_game_state, paddle.rect.centery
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
                            "[BALL BOUNCE] Fallback landing prediction also failed"
                        )

            actual_ball_x = ball.rect.centerx
            actual_paddle_x = paddle.rect.centerx

            if predicted_landing_x is not None:
                speed = ball.get_speed()
                new_vel_x = int(offset * speed)
                prediction_error = abs(actual_ball_x - predicted_landing_x)
                logger.info(
                    f"[BALL BOUNCE SUCCESS] [OK] Мяч успешно отскочил от платформы! "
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
                    f"[BALL BOUNCE SUCCESS] [OK] Мяч успешно отскочил от платформы! "
                    f"Позиция мяча: {actual_ball_x:.1f}px, "
                    f"Скорость мяча: вх({ball.vel_x:.0f},{ball.vel_y:.0f}) "
                    f"исх({new_vel_x:.0f},{-speed:.0f}) speed={speed:.0f}, "
                    f"offset={offset:.2f}, "
                    f"Предсказано: НЕ ДОСТУПНА, "
                    f"Платформа: {actual_paddle_x:.1f}px"
                )
        except Exception as e:
            logger.debug(f"[BALL BOUNCE LOG ERROR] Ошибка логирования: {e}")

    ball.bounce_vertical()
    if ball.vel_y >= 0:
        ball.vel_y = -ball.get_speed()

    # ✅ НЕПРЕРЫВНЫЙ УГОЛ ОТСКОКА: вместо 3 дискретных зон.
    # offset в [-0.88, 0.88] — позиция удара относительно центра платформы.
    # Коэффициент K линейно растёт от CENTER_K (центр) до OUTER_K (края),
    # давая AI плавный контроль угла отскока через позиционирование платформы.
    speed = ball.get_speed()
    abs_offset = abs(offset)
    k = PADDLE_ZONE_CENTER_K + (abs_offset / 0.88) * (
        PADDLE_ZONE_OUTER_K - PADDLE_ZONE_CENTER_K
    )
    direction = 1 if offset >= 0 else -1
    ball.vel_x = direction * max(1, int(speed * k))

    # ✅ ИСПРАВЛЕНИЕ: Запрет идеального угла 45° который вызывает неуловимый мяч
    # max_offset больше не нужен — углы фиксированы зонами

    # ✅ ИСПРАВЛЕНИЕ: ПРИНУДИТЕЛЬНЫЙ ОТКАТ УДАЛЁН!
    # Мяч уже стоит ТОЧНО на верхней границе платформы в точке столкновения
    # Нет необходимости отодвигать его назад - отскок происходит ровно из этой точки

    ball._just_bounced = True
    if not hasattr(ball, "_bounce_frame"):
        ball._bounce_frame = 0
    ball._bounce_frame = frame_counter

    # Минимальный horizontal velocity чтобы мяч не летел строго вертикально.
    # Фиксированный низкий порог: не перезаписывает угол прицеливания,
    # только предотвращает vel_x=0 (чисто вертикальный отскок).
    min_horizontal_speed = max(1, int(ball.get_speed() * 0.08))
    if abs(ball.vel_x) < min_horizontal_speed:
        direction = 1 if offset >= 0 else -1
        ball.vel_x = direction * min_horizontal_speed

    if not hasattr(ball, "_last_vel_x"):
        ball._last_vel_x = 0
    if abs(ball._last_vel_x) <= 1 and abs(ball.vel_x) <= 1:
        ball.vel_x = min_horizontal_speed * (1 if offset >= 0 else -1)
    ball._last_vel_x = ball.vel_x

    # ✅ FIX #2: Пустые отскоки — принудительно УВЕЛИЧИВАЕМ горизонтальную скорость
    # до гарантированно достаточной (min_horizontal_speed + случайный запас),
    # чтобы мяч не летел почти вертикально и мог задеть кирпичи.
    if ai_player is not None and hasattr(ai_player, "empty_bounce_tracker"):
        empty = ai_player.empty_bounce_tracker.get(
            "consecutive_empty_bounces", 0
        )
        if empty > 2:
            min_h = min_horizontal_speed
            required_h = min_h + random.randint(3, 6)
            direction = 1 if ball.vel_x >= 0 else -1
            prev_x = ball.vel_x
            ball.vel_x = direction * required_h
            ball._last_vel_x = ball.vel_x
            _bounce_logger.warning(
                f"[EMPTY BOUNCE FORCE] empty={empty}, "
                f"vel_x {prev_x} -> {ball.vel_x}"
            )
            # Сбрасываем счётчик — не штрафуем повторно за этот же отскок
            ai_player.empty_bounce_tracker["consecutive_empty_bounces"] = 0
            _bounce_logger.warning(
                f"[EMPTY BOUNCE FORCE] empty={empty}, "
                f"vel_x {prev_x} -> {ball.vel_x}"
            )

    max_horizontal = ball.get_speed()
    ball.vel_x = max(-max_horizontal, min(max_horizontal, ball.vel_x))

    if ball.vel_y == 0:
        ball.vel_y = -ball.get_speed()
    elif ball.vel_y >= 0:
        ball.vel_y = -ball.get_speed()
    if abs(ball.vel_y) < ball.get_speed():
        ball.vel_y = -ball.get_speed()

    # Принудительная коррекция позиции мяча после отскока
    # Если мяч оказался ВНУТРИ или НА платформе (из-за туннелирования), выталкиваем его наверх
    ball_radius = BALL_SIZE // 2
    if ball.rect.bottom >= paddle.rect.top:
        ball.rect.centery = paddle.rect.top - ball_radius - 1

    # Запоминаем точку отскока от платформы для диагностики (флаг Space)
    ball.last_bounce_type = "paddle"
    ball.last_bounce_x = ball.rect.centerx
    ball.last_bounce_y = paddle.rect.top
    ball.last_bounce_frame = frame_counter

    # ДИАГНОСТИКА: фактический offset vs предсказанный trajectory predictor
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
            gs.ball_position = GSPoint(ball.rect.centerx, ball.rect.centery)
            trajectory = (
                ai_player.trajectory_predictor.get_optimized_trajectory(
                    gs, 500
                )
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
                    f"факт: offset={actual_offset:.3f} vel=({ball.vel_x},{ball.vel_y}) | "
                    f"5-я: ({fifth_above.x:.0f},{fifth_above.y:.0f})"
                    if fifth_above
                    else f"[TRAJECTORY DEBUG] Отскок кадр={frame_counter} | "
                    f"факт: offset={actual_offset:.3f} vel=({ball.vel_x},{ball.vel_y}) | НЕТ 5-й точки"
                )
        except Exception:
            logger.debug(
                "[BOUNCE] Trajectory debug logging failed (non-critical)"
            )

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


def handle_ball_stuck(
    ball: Ball,
    paddle: Paddle,
    frame_counter: int,
    game_started: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
) -> None:
    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Мяч прилип! Обрабатываем...")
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
            "BALL_STUCK_DETECTED",
        )

    ball_radius = BALL_SIZE // 2
    ball.rect.centery = paddle.rect.top - ball_radius - 15
    if ball.rect.colliderect(paddle.rect):
        ball.rect.centery = paddle.rect.top - ball_radius - 25
    if ball.vel_y <= 0:
        ball.vel_y = -ball.get_speed()
    if abs(ball.vel_x) < 2:
        ball.vel_x = random.choice([-ball.get_speed(), ball.get_speed()])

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
            "BALL_STUCK_FIXED",
        )
