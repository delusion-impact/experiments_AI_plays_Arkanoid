"""
Module: brick_collisions
Contains: check_brick_collisions
"""

import sys
from typing import Tuple, Optional, Any

import pygame

from game.game_config import BALL_SIZE, SEPARATION_ZONE_TOP
from game.game_models import Ball
from ai.ai_player import AIPlayer


def check_brick_collisions(
    ball: Ball,
    bricks: list,
    frame_counter: int,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
) -> Tuple[int, Optional[Any]]:
    """

    Проверяет столкновения мяча с кирпичами.
    ✅ Sub-stepping для предотвращения тоннелирования на высокой скорости.

    """

    hit_index = -1

    prev_bottom = ball.rect.bottom - ball.vel_y
    if bricks and (prev_bottom <= SEPARATION_ZONE_TOP + 50 or ball.rect.bottom <= SEPARATION_ZONE_TOP + 50):

        if frame_counter <= 3:
            logger.debug(f"[AI DEBUG] Проверяем столкновения с кубиками...")

        try:
            ball_radius = BALL_SIZE // 2
            step_px = max(1, ball_radius)
            total_dx = ball.vel_x
            total_dy = ball.vel_y
            max_step = max(abs(total_dx), abs(total_dy))
            steps = max(1, (max_step + step_px - 1) // step_px)

            for i in range(steps):
                t = (i + 1) / steps
                cx = ball.rect.centerx - total_dx + int(total_dx * t)
                cy = ball.rect.centery - total_dy + int(total_dy * t)
                test_rect = pygame.Rect(cx - ball_radius, cy - ball_radius, BALL_SIZE, BALL_SIZE)
                hit_index = test_rect.collidelist(bricks)
                if hit_index != -1:
                    break

            if frame_counter <= 3:
                logger.debug(f"[AI DEBUG] hit_index={hit_index}")

        except Exception as e:

            if not getattr(sys, "frozen", False):

                print(f"[ERROR] Ошибка в collidelist: {e}")

                import traceback

                traceback.print_exc()

            hit_index = -1

    if hit_index != -1:

        if frame_counter <= 3:

            logger.debug(f"[AI DEBUG] Попадание в кубик! hit_index={hit_index}")

        ball.bounce_vertical()

        destroyed_brick = bricks.pop(hit_index)

        # КРИТИЧНО: При попадании в кубик сбрасываем счетчик отбитий в пустоту

        if training_mode and ai_player is not None:

            ai_player.empty_bounce_tracker["consecutive_empty_bounces"] = 0

            ai_player.empty_bounce_tracker["ceiling_bounces"] = 0

        # Обучаем AI на результате попадания в кубик

        if training_mode and ai_player is not None:

            try:

                ai_result = {
                    "action_type": "brick_hit",
                    "success": True,
                    "confidence": 1.0,
                    "bricks_destroyed": [
                        {"x": destroyed_brick.x, "y": destroyed_brick.y}
                    ],
                    "remaining_bricks": len(bricks),
                    "ball_speed": ball.get_speed(),
                }

                ai_player.learn_from_result(ai_result)

            except Exception as e:

                if not getattr(sys, "frozen", False):

                    print(f"[ERROR] Ошибка при обучении AI: {e}")

                    import traceback

                    traceback.print_exc()

        return 1, destroyed_brick

    else:

        if frame_counter <= 3:

            logger.debug(f"[AI DEBUG] Столкновений с кубиками нет")

        # КРИТИЧНО: Мяч не попал в кубики - проверяем, был ли отскок от потолка

        # Если был отскок от потолка и мяч не попал в кубики - это отбитие в пустоту

        if training_mode and ai_player is not None:

            ceiling_bounces = (
                ai_player.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
            )

            if ceiling_bounces > 0:

                # Мяч отскочил от потолка и не попал в кубики - увеличиваем счетчик

                ai_player.empty_bounce_tracker["consecutive_empty_bounces"] += 1

                # Логируем отбитие в пустоту (paddle не нужен для этой функции)

                # Примечание: paddle не передается в эту функцию, поэтому логирование движения пропущено

                # Сбрасываем счетчик отскоков от потолка для следующей проверки

                ai_player.empty_bounce_tracker["ceiling_bounces"] = 0

        return 0, None
