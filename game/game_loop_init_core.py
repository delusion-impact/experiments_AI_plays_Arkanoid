"""
Модуль инициализации игры для PyGameBall.py (ядро).

Содержит функции для инициализации pygame, создания объектов игры
и настройки начального состояния.
"""

from __future__ import annotations

import sys
import time
from typing import TYPE_CHECKING, Any, Optional, Tuple

import pygame  # pyright: ignore[reportMissingImports]

from .game_loop_init_helpers import load_background_music

if TYPE_CHECKING:
    from ai.ai_player import AIPlayer

try:
    from .game_config import (
        BALL_SPEED_DEFAULT,
        BALL_SPEED_MAX,
        BRICK_COLS,
        BRICK_ROWS,
        MAX_LIVES,
        RANDOM_BALL_START_DIRECTION,
        SCREEN_HEIGHT,
        SCREEN_WIDTH,
    )
    from .game_models import Ball, Paddle
    from .game_utils import (
        build_bricks,
        create_ai_player,
        set_random_ball_angle,
    )
    from .settings import SettingsManager
except ImportError:
    from game.game_config import (
        BALL_SPEED_DEFAULT,
        BALL_SPEED_MAX,
        BRICK_COLS,
        BRICK_ROWS,
        MAX_LIVES,
        RANDOM_BALL_START_DIRECTION,
        SCREEN_HEIGHT,
        SCREEN_WIDTH,
    )
    from game.game_models import Ball, Paddle
    from game.game_utils import (
        build_bricks,
        create_ai_player,
        set_random_ball_angle,
    )
    from game.settings import SettingsManager


def initialize_pygame() -> (
    Tuple[
        pygame.Surface, pygame.time.Clock, pygame.font.Font, pygame.font.Font
    ]
):
    startup_start_time = time.time()

    pygame.init()
    try:
        pygame.mixer.init()
    except pygame.error:
        pass
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Арканоид")

    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 20)
    big_font = pygame.font.SysFont("arial", 42, bold=True)

    screen.fill((10, 10, 30))
    pygame.display.flip()

    if not getattr(sys, "frozen", False):
        pygame_init_time = time.time() - startup_start_time

    return screen, clock, font, big_font



def initialize_managers() -> SettingsManager:
    settings_manager = SettingsManager()
    return settings_manager



def initialize_game_objects(
    settings_manager: SettingsManager,
) -> Tuple[Paddle, Ball, list, int]:
    paddle = Paddle()
    ball = Ball()
    ball_speed = settings_manager.get_ball_speed()
    ball.set_speed(ball_speed)
    ball.reset(paddle.rect)
    ball.vel_y = 0
    bricks = build_bricks()
    score = 0

    return paddle, ball, bricks, score


def initialize_game_variables() -> dict:
    return {
        "score": 0,
        "lives_left": MAX_LIVES,
        "game_over": False,
        "game_started": False,
        "running": True,
        "sound_enabled": True,
        "training_mode": True,
        "training_rounds": 0,
        "ai_player": None,
    }


def create_ai_player_system(logger: Any) -> Optional[AIPlayer]:
    logger.debug(f"[AI DEBUG] Создание AIPlayer... training_mode=True")
    try:
        ai_player = create_ai_player(
            SCREEN_WIDTH, SCREEN_HEIGHT, debug_mode=True
        )
        logger.debug(
            f"[AI DEBUG] Новый AIPlayer создан. Обучение будет продолжено..."
        )
        return ai_player
    except Exception as e:
        logger.error(f"[ERROR] Ошибка при создании AIPlayer: {e}")
        import traceback

        traceback.print_exc()
        try:
            ai_player = create_ai_player(
                SCREEN_WIDTH, SCREEN_HEIGHT, debug_mode=True
            )
            return ai_player
        except Exception:
            if not getattr(sys, "frozen", False):
                print(
                    f"[ERROR] Критическая ошибка: не удалось создать AIPlayer"
                )
            raise


def setup_ai_player_for_training(
    ai_player: Optional[AIPlayer],
    ball: Ball,
    settings_manager: SettingsManager,
    logger: Any,
) -> None:
    if ai_player is None:
        raise RuntimeError("ai_player должен быть создан в режиме обучения")

    if hasattr(ai_player, "set_settings_manager"):
        ai_player.set_settings_manager(settings_manager)

    ai_player.activate()

    ball_speed = settings_manager.get_ball_speed()
    ball.set_speed(ball_speed)

    if hasattr(ai_player, "performance_metrics"):
        ai_player.performance_metrics["current_ball_speed"] = ball_speed



def save_training_data_on_exit(
    training_mode: bool,
    ai_player: Optional[Any],
    training_rounds: int,
    logger: Any,
) -> None:
    if training_mode:
        try:
            if (
                ai_player
                and ai_player.performance_metrics.get("games_played", 0) > 0
            ):
                ai_player.save_learning_data()
                if not getattr(sys, "frozen", False):
                    print(
                        f"[AI] Режим обучения завершен. Сыграно матчей: {training_rounds}"
                    )
                    print("[AI] Данные обучения сохранены.")
            else:
                logger.debug(
                    f"[AI DEBUG] Данные обучения не сохранены - не было сыграно игр (games_played={ai_player.performance_metrics.get('games_played', 0) if ai_player else 0})"
                )
        except Exception as e:
            if not getattr(sys, "frozen", False):
                print(
                    f"[AI] Предупреждение: не удалось сохранить данные обучения: {e}"
                )


def finalize_game_setup(
    ball: Ball,
    paddle: Paddle,
    training_mode: bool,
    ai_player: Optional[Any],
    settings_manager: Any,
    logger: Any,
    game_start_time: float,
) -> None:
    if training_mode and ai_player is not None:
        setup_ai_player_for_training(ai_player, ball, settings_manager, logger)

    if RANDOM_BALL_START_DIRECTION:
        ball.vel_x, ball.vel_y = set_random_ball_angle(ball)
    else:
        ball.vel_x = ball.get_speed()
        ball.vel_y = -ball.get_speed()

    logger.debug(
        f"[AI DEBUG] Игра настроена, game_started=True, ball.vel_x={ball.vel_x}, ball.vel_y={ball.vel_y}, random_start={RANDOM_BALL_START_DIRECTION}"
    )

    if not getattr(sys, "frozen", False):
        print()
        print(f"[GAME START] Игра запущена!")
        try:
            from ai.ai_player_match_processing import AIPlayerMatchProcessingMixin
            AIPlayerMatchProcessingMixin._next_game_banner = (
                f"[GAME START] Скорость: {ball.get_speed()}  "
                f"Кирпичей: {BRICK_ROWS * BRICK_COLS}"
            )
        except Exception:
            pass
        print()


def setup_logging(logger_name: str = "game.PyGameBall") -> Any:
    try:
        import logging

        from ai.logging_config import get_logger, setup_root_logger

        setup_root_logger()
        logger = get_logger(logger_name)
    except (ImportError, ModuleNotFoundError):
        import logging

        logging.basicConfig(
            level=logging.DEBUG,
            format="%(asctime)s - %(name)s - %(levelname)s - "
                   "%(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        logger = logging.getLogger(logger_name)
    return logger


def init_pygame_and_display() -> (
    Tuple[pygame.Surface, pygame.time.Clock, pygame.font.Font,
          pygame.font.Font, Any]
):
    screen, clock, font, big_font = initialize_pygame()
    settings_manager = initialize_managers()
    load_background_music()
    return screen, clock, font, big_font, settings_manager
