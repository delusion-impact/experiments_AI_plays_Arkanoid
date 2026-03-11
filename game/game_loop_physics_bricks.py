"""
Столкновения мяча с кирпичами в отдельном модуле, выделенном из game_loop_physics.py.
"""

import sys
from typing import Tuple, Optional, Any

try:
    from .game_config import SEPARATION_ZONE_TOP
    from .game_models import Ball
    from ai.ai_player import AIPlayer
except ImportError:
    from game.game_config import SEPARATION_ZONE_TOP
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
    Returns:
        Tuple: (score_increase, destroyed_brick)
    """
    hit_index = -1
    if bricks and ball.rect.bottom <= SEPARATION_ZONE_TOP + 50:
        if frame_counter <= 3:
            logger.debug(f"[AI DEBUG] Проверяем столкновения с кубиками...")
        try:
            hit_index = ball.rect.collidelist(bricks)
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

        if training_mode and ai_player is not None:
            ai_player.empty_bounce_tracker["consecutive_empty_bounces"] = 0
            ai_player.empty_bounce_tracker["ceiling_bounces"] = 0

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

    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Столкновений с кубиками нет")

    if training_mode and ai_player is not None:
        ceiling_bounces = ai_player.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
        if ceiling_bounces > 0:
            ai_player.empty_bounce_tracker["consecutive_empty_bounces"] += 1
            ai_player.empty_bounce_tracker["ceiling_bounces"] = 0

    return 0, None

