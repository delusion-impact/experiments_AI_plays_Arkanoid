"""
Отскок мяча от верхней грани платформы — фасадный модуль.

Функции распределены по двум подмодулям:
- game_loop_physics_paddle_bounce_core — физика отскока (offset, угол, позиция)
- game_loop_physics_paddle_bounce_ai — AI-специфичная обработка (реакция, траектория, обучение)
"""

from typing import Any, Optional

try:
    from ai.ai_player import AIPlayer

    from .game_models import Ball, Paddle
except ImportError:
    from ai.ai_player import AIPlayer
    from game.game_models import Ball, Paddle

from .game_loop_physics_paddle_bounce_ai import (  # noqa: F401
    _log_bounce_trajectory,
    _predict_bounce_landing,
    _track_reaction_time,
    _update_ai_after_bounce,
)
from .game_loop_physics_paddle_bounce_core import (  # noqa: F401
    _apply_bounce_angle,
    _calculate_bounce_offset,
    _correct_ball_position,
)


def handle_paddle_top_bounce(
    ball: Ball,
    paddle: Paddle,
    frame_counter: int,
    ai_player: Optional[AIPlayer],
    logger: Any,
    bricks: list,
) -> None:
    _track_reaction_time(ai_player, ball, paddle)

    offset_px, offset = _calculate_bounce_offset(ball, paddle)

    _predict_bounce_landing(ball, paddle, ai_player, logger, offset, offset_px)

    _apply_bounce_angle(ball, paddle, offset, frame_counter)

    _correct_ball_position(ball, paddle, frame_counter)

    _log_bounce_trajectory(
        ball, paddle, ai_player, logger, frame_counter, offset_px
    )

    _update_ai_after_bounce(ball, paddle, ai_player, bricks, offset)
