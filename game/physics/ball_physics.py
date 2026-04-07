"""
Module: ball_physics
"""

from game.game_loop_physics_ball import update_ball_physics
from game.game_loop_physics_paddle import (
    check_paddle_collisions,
    handle_paddle_top_bounce,
    handle_ball_stuck,
)

__all__ = [
    "update_ball_physics",
    "check_paddle_collisions",
    "handle_paddle_top_bounce",
    "handle_ball_stuck",
]
