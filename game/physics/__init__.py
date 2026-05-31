"""
Physics module for game ball and collision handling.

Modules:
- ball_physics: Basic ball movement and paddle collisions
- brick_collisions: Brick collision detection
- game_state_loss: Ball loss handling
- game_state_restart: Game restart logic
- game_state_collision: Paddle side collision handling
- *victory check встроена в game_state_restart*
- main_physics: Main processing function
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
