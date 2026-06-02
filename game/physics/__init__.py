"""
Physics module for game ball and collision handling (facade).

Re-exports physics functions from their canonical locations for
convenience. All actual implementations live in:
- game/game_loop_physics_*.py (primary)
- game/physics/brick_collisions.py
- game/physics/game_state_loss.py
- game/physics/game_state_restart*.py
"""

from game.game_loop_physics_ball import (
    update_ball_physics,
)

from game.game_loop_physics_paddle import (
    check_paddle_collisions,
    handle_paddle_top_bounce,
    handle_ball_stuck,
)

from game.physics.brick_collisions import (
    check_brick_collisions,
)

from game.physics.game_state_loss import (
    handle_ball_loss,
    handle_all_lives_lost_after_ball_loss,
)

from game.physics.game_state_restart import (
    handle_game_restart_training,
    apply_restart_result,
    position_ball_on_paddle,
)

from game.physics.game_state_restart_helpers import (
    set_random_ball_angle,
    create_new_game_objects,
    finalize_game_restart,
)

from game.game_loop_physics_restart import (
    handle_paddle_side_collision,
    handle_victory_check,
)

from game.game_loop_physics import (
    process_ball_physics_and_collisions,
)

__all__ = [
    "update_ball_physics",
    "check_paddle_collisions",
    "handle_paddle_top_bounce",
    "handle_ball_stuck",
    "check_brick_collisions",
    "handle_ball_loss",
    "handle_all_lives_lost_after_ball_loss",
    "handle_game_restart_training",
    "apply_restart_result",
    "position_ball_on_paddle",
    "set_random_ball_angle",
    "create_new_game_objects",
    "finalize_game_restart",
    "handle_paddle_side_collision",
    "handle_victory_check",
    "process_ball_physics_and_collisions",
]
