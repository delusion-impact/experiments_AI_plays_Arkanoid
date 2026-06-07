"""
Столкновения с платформой и реакции (отскок/залипание) — фасадный модуль.

Функции распределены по двум подмодулям:
- game_loop_physics_paddle_collision — обнаружение столкновений, залипание
- game_loop_physics_paddle_bounce — обработка отскока от верхней грани
"""

from .game_loop_physics_paddle_collision import (  # noqa: F401
    _check_sub_stepping,
    _check_vertical_proximity,
    _check_side_collision,
    check_paddle_collisions,
    handle_ball_stuck,
)
from .game_loop_physics_paddle_bounce import (  # noqa: F401
    _track_reaction_time,
    _calculate_bounce_offset,
    _predict_bounce_landing,
    _apply_bounce_angle,
    _handle_empty_bounce_force,
    _correct_ball_position,
    _log_bounce_trajectory,
    _update_ai_after_bounce,
    handle_paddle_top_bounce,
)
