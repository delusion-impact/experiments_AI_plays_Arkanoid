"""
Столкновения мяча с кирпичами в отдельном модуле, выделенном из game_loop_physics.py.
"""

import sys
import threading
from typing import Any, Optional, Tuple

import pygame

try:
    from ai.ai_player import AIPlayer

    from .game_config import BALL_SIZE, SEPARATION_ZONE_TOP
    from .game_models import Ball
except ImportError:
    from ai.ai_player import AIPlayer
    from game.game_config import BALL_SIZE, SEPARATION_ZONE_TOP
    from game.game_models import Ball


def _run_learn_from_result(ai_player: AIPlayer, ai_result: dict) -> None:
    try:
        ai_player.learn_from_result(ai_result)
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка при обучении AI: {e}")
            import traceback

            traceback.print_exc()


def check_brick_collisions(
    ball: Ball,
    bricks: list,
    frame_counter: int,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
) -> Tuple[int, Optional[Any]]:
    """
    Returns:
        Tuple: (score_increase, destroyed_brick)
    """
    hit_index = -1
    # ✅ ИСПРАВЛЕНИЕ: Sub-stepping collision detection
    # Проблема: на скорости 29px/frame мяч перемещается за кадр дальше, чем высота кирпича (20px).
    # ball.rect.collidelist(bricks) проверяет ТОЛЬКО финальную позицию, пропуская кирпичи
    # на промежуточных позициях (т.н. tunneling).
    # Решение: делим траекторию на шаги по 8px (радиус мяча) и проверяем каждый шаг.
    # Это гарантирует обнаружение любого пересечения с кирпичом независимо от
    # скорости.
    prev_bottom = ball.rect.bottom - ball.vel_y
    if bricks and (
        prev_bottom <= SEPARATION_ZONE_TOP + 50
        or ball.rect.bottom <= SEPARATION_ZONE_TOP + 50
    ):
        if frame_counter <= 3:
            logger.debug("[AI DEBUG] Проверяем столкновения с кубиками...")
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
                test_rect = pygame.Rect(
                    cx - ball_radius, cy - ball_radius, BALL_SIZE, BALL_SIZE
                )
                hit_index = test_rect.collidelist(bricks)
                if hit_index != -1:
                    break

            if frame_counter <= 3:
                logger.debug(f"[AI DEBUG] hit_index={hit_index}")
        except Exception as e:
            if not getattr(sys, "frozen", False):
                print(f"[ERROR] Ошибка в sub-step collidelist: {e}")
                import traceback

                traceback.print_exc()
            hit_index = -1

    if hit_index != -1:
        if frame_counter <= 3:
            logger.debug(
                f"[AI DEBUG] Попадание в кубик! hit_index={hit_index}"
            )
        ball.bounce_vertical()
        destroyed_brick = bricks.pop(hit_index)

        if (
            ai_player is not None
            and hasattr(ai_player, "current_game_state")
            and ai_player.current_game_state is not None
        ):
            ai_player.current_game_state.remaining_bricks = bricks[:]
            ai_player.current_game_state.brick_coordinates = [
                (b.centerx, b.centery) for b in bricks
            ]

        if training_mode and ai_player is not None:
            ai_player.empty_bounce_tracker["consecutive_empty_bounces"] = 0
            ai_player.empty_bounce_tracker["ceiling_bounces"] = 0

        if training_mode and ai_player is not None:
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
            threading.Thread(
                target=_run_learn_from_result,
                args=(ai_player, ai_result),
                daemon=True,
            ).start()

        return 1, destroyed_brick

    if frame_counter <= 3:
        logger.debug("[AI DEBUG] Столкновений с кубиками нет")

    if training_mode and ai_player is not None:
        # Пустой отскок считаем один раз — на кадре самого отскока от потолка.
        # ceiling_bounces НЕ обнуляем: он должен накапливаться до попадания
        # в блок, чтобы детекторы зацикливания его видели.
        tracker = ai_player.empty_bounce_tracker
        if tracker.get("ceiling_bounce_this_frame", False):
            tracker["consecutive_empty_bounces"] = (
                tracker.get("consecutive_empty_bounces", 0) + 1
            )

    return 0, None
