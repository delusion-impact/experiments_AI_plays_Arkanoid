"""
Модуль отрисовки игры для PyGameBall.py.

Содержит функции для отрисовки игровых объектов, UI и обновления экрана.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

import pygame  # pyright: ignore[reportMissingImports]

if TYPE_CHECKING:
    from ai.ai_player import AIPlayer

try:
    from .game_config import BALL_SIZE, FPS, SCREEN_HEIGHT, SCREEN_WIDTH
    from .game_models import Ball, Paddle
    from .game_rendering import draw_bricks, draw_hud, draw_vector_legend
    from .game_state_container import game_state
except ImportError:
    from game.game_config import FPS, SCREEN_HEIGHT, SCREEN_WIDTH
    from game.game_models import Ball, Paddle
    from game.game_rendering import draw_bricks, draw_hud, draw_vector_legend
    from game.game_state_container import game_state


def render_game_frame(
    screen: pygame.Surface,
    ball: Ball,
    paddle: Paddle,
    bricks: list,
    score: int,
    lives_left: int,
    font: pygame.font.Font,
    big_font: pygame.font.Font,
    clock: pygame.time.Clock,
    frame_counter: int,
    game_started: bool,
    training_mode: bool,
    training_rounds: int,
    ai_player: Optional[AIPlayer],
    logger: Any,
) -> None:
    """
    Отрисовывает один кадр игры.

    Args:
        screen: Поверхность pygame для отрисовки
        ball: Объект мяча
        paddle: Объект платформы
        bricks: Список кирпичей
        score: Текущий счет
        lives_left: Количество жизней
        font: Шрифт для текста
        big_font: Большой шрифт для заголовков
        clock: Объект clock для управления FPS
        frame_counter: Счетчик кадров
        game_started: Флаг запуска игры
        training_mode: Режим обучения
        training_rounds: Количество раундов обучения
        ai_player: Объект AI игрока
        logger: Логгер
    """
    # КРИТИЧНО: Отрисовка игры
    screen.fill((10, 10, 30))  # Темно-синий фон
    draw_bricks(screen, bricks)  # Отрисовка кубиков

    # Отрисовка платформы с цветными секциями для подсказки направления отскока
    left_rect = pygame.Rect(
        paddle.rect.x,
        paddle.rect.y,
        paddle.rect.width // 3,
        paddle.rect.height,
    )
    pygame.draw.rect(
        screen, (255, 0, 0), left_rect
    )  # Красный для отскока влево
    mid_rect = pygame.Rect(
        paddle.rect.x + paddle.rect.width // 3,
        paddle.rect.y,
        paddle.rect.width // 3,
        paddle.rect.height,
    )
    pygame.draw.rect(
        screen, (240, 240, 240), mid_rect
    )  # Белый для прямого отскока
    right_rect = pygame.Rect(
        paddle.rect.x + 2 * paddle.rect.width // 3,
        paddle.rect.y,
        paddle.rect.width - 2 * paddle.rect.width // 3,
        paddle.rect.height,
    )
    pygame.draw.rect(
        screen, (0, 0, 255), right_rect
    )  # Синий для отскока вправо
    pygame.draw.ellipse(screen, (230, 90, 90), ball.rect)

    # Визуализация отладочной информации AI системы
    if training_mode and ai_player is not None:
        # Синхронизируем позицию платформы в game_state перед отрисовкой траектории
        if (
            hasattr(ai_player, "current_game_state")
            and ai_player.current_game_state is not None
            and hasattr(ai_player.current_game_state, "paddle_position")
        ):
            gs = ai_player.current_game_state
            gs.paddle_position.x = paddle.rect.centerx
            gs.ball_last_vel_x = getattr(ball, "_last_vel_x", 0)
            gs.paddle_velocity_x = getattr(paddle, "_velocity_x", 0.0)
        ai_player.visualize_debug_info(screen)

    draw_hud(
        screen,
        score,
        lives_left,
        font,
        ball,
        training_mode,
        ai_player,
    )

    if game_state.game.show_vectors and ai_player is not None:
        draw_vector_legend(screen, font)

    if not game_started:
        start_hint = big_font.render(
            f"Раунд: {training_rounds + 1}",
            True,
            (0, 255, 255),
        )
        start_rect = start_hint.get_rect(
            center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        )
        screen.blit(start_hint, start_rect)

    pygame.display.flip()
    clock.tick(FPS)
