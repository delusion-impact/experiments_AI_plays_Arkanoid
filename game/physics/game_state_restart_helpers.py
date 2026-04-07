"""
Module: game_state_restart_helpers
Вспомогательные функции для перезапуска игры.
"""

import sys
import time
import math
import random
from typing import Tuple, Any, Optional

try:
    from ..game_models import Ball, Paddle
    from ..game_config import (
        MAX_LIVES,
        RANDOM_BALL_START_DIRECTION,
    )
    from ..game_utils import build_bricks
except ImportError:
    from game.game_models import Ball, Paddle
    from game.game_config import (
        MAX_LIVES,
        RANDOM_BALL_START_DIRECTION,
    )
    from game.game_utils import build_bricks


def set_random_ball_angle(ball: Ball) -> Tuple[int, int]:
    """Устанавливает рандомный угол для мяча (исключая почти вертикальные углы)."""
    import math as math_module

    use_left_sector = random.choice([True, False])
    if use_left_sector:
        angle_degrees = random.uniform(-60, -30)
    else:
        angle_degrees = random.uniform(30, 60)

    angle_radians = math_module.radians(angle_degrees)
    speed = ball.get_speed()

    vel_x = int(speed * math_module.sin(angle_radians))
    vel_y = int(-speed * math_module.cos(angle_radians))

    if vel_y > 0:
        vel_y = -vel_y

    if vel_x == 0 and vel_y == 0:
        vel_x = speed if random.choice([True, False]) else -speed
        vel_y = -speed

    return vel_x, vel_y


def create_new_game_objects(
    ai_player: Any, settings_manager: Any, is_victory: bool
) -> Tuple[Paddle, Ball, list]:
    """Создает новые объекты игры при перезапуске."""
    new_paddle = Paddle()
    new_ball = Ball()

    target_speed = settings_manager.get_ball_speed()
    new_ball.set_speed(target_speed, settings_manager)

    new_ball.reset(new_paddle.rect)
    new_ball.vel_y = 0

    try:
        from ..level_generator import generate_new_level
    except ImportError:
        try:
            from game.level_generator import generate_new_level
        except ImportError:
            generate_new_level = None

    try:
        from ..game_config import ENABLE_LEVEL_GENERATION
    except ImportError:
        try:
            from game.game_config import ENABLE_LEVEL_GENERATION
        except ImportError:
            ENABLE_LEVEL_GENERATION = False

    if is_victory and ENABLE_LEVEL_GENERATION and generate_new_level is not None:
        new_bricks = generate_new_level()
        print(f"[LEVEL GEN] {len(new_bricks)}")
    else:
        new_bricks = build_bricks()

    if RANDOM_BALL_START_DIRECTION:
        new_ball.vel_x, new_ball.vel_y = set_random_ball_angle(new_ball)
    else:
        new_ball.vel_x = new_ball.get_speed()
        new_ball.vel_y = -new_ball.get_speed()

    return new_paddle, new_ball, new_bricks


def finalize_game_restart(
    ai_player: Any, new_paddle: Paddle, new_ball: Ball, new_bricks: list, is_victory: bool
) -> float:
    """Финализирует перезапуск игры, обновляет состояние AI и логирует событие."""
    new_game_start_time = time.time()

    ai_player.update_game_state(new_ball, new_paddle, new_bricks, 0, int(new_game_start_time))

    if not getattr(sys, "frozen", False):
        restart_type = "ПОБЕДА" if is_victory else "ПОРАЖЕНИЕ"
        direction_info = "рандом" if RANDOM_BALL_START_DIRECTION else "фикс"
        angle_degrees = int(math.degrees(math.atan2(new_ball.vel_x, -new_ball.vel_y)))
        direction_text = (
            "влево" if new_ball.vel_x < 0 else "вправо" if new_ball.vel_x > 0 else "прямо"
        )

        print(f"[GAME RESTART] {restart_type}!")
        print(
            f"[GAME RESTART] ball: speed={new_ball.get_speed()}, dir={direction_text} ({direction_info}), "
            f"angle={angle_degrees}, vel_x={new_ball.vel_x}, vel_y={new_ball.vel_y} | "
            f"paddle: x={new_paddle.rect.x} | bricks: {len(new_bricks)}"
        )

    ai_player.performance_logger.log_ball_paddle_positions(
        new_ball.rect.centerx,
        new_ball.rect.centery,
        new_ball.vel_x,
        new_ball.vel_y,
        new_paddle.rect.x,
        new_paddle.rect.y,
        new_paddle.rect.width,
        new_paddle.rect.height,
        "GAME_RESTART_AFTER_WIN" if is_victory else "GAME_RESTART_AFTER_LOSS",
    )

    if ai_player.current_game_state:
        ai_player.performance_logger.log_game_start(ai_player.current_game_state)

    return new_game_start_time
