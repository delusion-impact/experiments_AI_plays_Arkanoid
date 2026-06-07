"""Логика перезапуска игры, обработки потери жизней и победы
в отдельном модуле, выделенном из game_loop_physics.py.
"""

import math
import random
import sys
import threading
import time
from typing import Any, Optional, Tuple

from ai.ai_player import AIPlayer

from . import game_state
from .game_config import (
    BALL_SIZE,
    BALL_SPEED_DEFAULT,
    BALL_SPEED_MAX,
    BALL_SPEED_MIN,
    BALL_SPEED_REDUCTION_ON_LOSS,
    BRICK_COLS,
    BRICK_ROWS,
    MAX_LIVES,
    RANDOM_BALL_START_DIRECTION,
)
from .game_loop_physics_restart_collision import (
    handle_all_lives_lost_after_ball_loss,
    handle_paddle_side_collision,
)
from .game_loop_physics_restart_training import (
    _run_restart_ai_processing,
    handle_game_restart_training,
    set_random_ball_angle,
)
from .game_loop_physics_restart_victory import (
    apply_restart_result,
    handle_victory_check,
)
from .game_models import Ball, Paddle
from .game_utils import build_bricks
