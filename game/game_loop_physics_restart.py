"""Логика перезапуска игры, обработки потери жизней и победы
в отдельном модуле, выделенном из game_loop_physics.py.
"""

import math
import random
import sys
import threading
import time
from typing import Tuple, Optional, Any

from .game_config import (
    BRICK_COLS,
    BRICK_ROWS,
    MAX_LIVES,
    BALL_SPEED_MAX,
    BALL_SPEED_DEFAULT,
    BALL_SPEED_MIN,
    BALL_SPEED_REDUCTION_ON_LOSS,
    RANDOM_BALL_START_DIRECTION,
    BALL_SIZE,
)
from .game_models import Ball, Paddle
from .game_utils import build_bricks
from ai.ai_player import AIPlayer
from . import game_state

from .game_loop_physics_restart_training import (
    _run_restart_ai_processing,
    set_random_ball_angle,
    handle_game_restart_training,
)
from .game_loop_physics_restart_collision import (
    handle_paddle_side_collision,
    handle_all_lives_lost_after_ball_loss,
)
from .game_loop_physics_restart_victory import (
    apply_restart_result,
    handle_victory_check,
)