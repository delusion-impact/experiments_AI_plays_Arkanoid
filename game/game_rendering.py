"""
Функции отрисовки для игры Арканоид.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

import pygame  # pyright: ignore[reportMissingImports]

if TYPE_CHECKING:
    from ai.ai_player import AIPlayer

try:
    from .game_config import (
        BALL_SIZE,
        BRICK_BORDER_COLOR,
        BRICK_COLORS,
        BRICK_COLS,
        SCREEN_HEIGHT,
        SCREEN_WIDTH,
    )
    from .game_models import Ball
except ImportError:
    from game.game_config import (
        BALL_SIZE,
        BRICK_BORDER_COLOR,
        BRICK_COLORS,
        BRICK_COLS,
        SCREEN_HEIGHT,
        SCREEN_WIDTH,
    )
    from game.game_models import Ball


def draw_bricks(screen: pygame.Surface, bricks: List[pygame.Rect]) -> None:
    """
    Отрисовывает все кирпичи на экране.

    Args:
        screen: Поверхность pygame для отрисовки
        bricks: Список прямоугольников кирпичей для отрисовки
    """
    for idx, brick in enumerate(bricks):
        color = BRICK_COLORS[idx // BRICK_COLS % len(BRICK_COLORS)]
        pygame.draw.rect(screen, color, brick)
        pygame.draw.rect(screen, BRICK_BORDER_COLOR, brick, 2)


def draw_hud(
    screen: pygame.Surface,
    score: int,
    lives_left: int,
    font: pygame.font.Font,
    ball: Ball,
    training_mode: bool = False,
    ai_player: Optional[AIPlayer] = None,
) -> None:
    """
    Отрисовывает HUD (информацию о счете, жизнях и скорости).

    Args:
        screen: Поверхность pygame для отрисовки
        score: Текущий счет игрока
        lives_left: Количество оставшихся жизней
        font: Шрифт для отрисовки текста
        ball: Объект мяча для получения скорости
        training_mode: Режим обучения
        ai_player: Опциональный объект AI игрока
    """
    game_value = 0
    speed_display = ball.get_speed()

    if ai_player is not None and isinstance(
        ai_player.performance_metrics, dict
    ):
        game_value = ai_player.performance_metrics.get(
            "game_session_counter", 1
        )
        ai_speed = ai_player.performance_metrics.get("current_ball_speed")
        if ai_speed is not None and ai_speed > 0:
            speed_display = ai_speed

    hud_parts = []

    if ai_player is not None:
        # ✅ Intercept метрика
        intercept_value = 0
        try:
            if (
                hasattr(ai_player, "reaction_time_tracker")
                and ai_player.reaction_time_tracker is not None
            ):
                ai_player.reaction_time_tracker.calculate_metrics()
                metrics = ai_player.reaction_time_tracker.get_metrics()
                intercept_value = metrics.intercept_success_rate
        except Exception:
            intercept_value = 0.0

        # BEST: лучшая метрика эффективности MetricB (0-100) с момента запуска
        best_eff = 0.0
        try:
            if hasattr(ai_player, "performance_metrics") and isinstance(
                ai_player.performance_metrics, dict
            ):
                best_eff = ai_player.performance_metrics.get(
                    "best_efficiency", 0.0
                )
        except Exception:
            best_eff = 0.0
        best_display = f"{best_eff:.0f}/100"

        hud_parts.extend(
            [
                f"games: {game_value}",
                f"best: {best_display}",
                f"intercept: {intercept_value:.0%}",
            ]
        )

    hud_parts.extend(
        [
            f"жизни: {lives_left}",
            f"скорость: {speed_display:.0f}",
        ]
    )

    text = " | ".join(hud_parts)

    surf = font.render(
        text,
        True,
        (255, 255, 255),
    )
    screen.blit(surf, (SCREEN_WIDTH - surf.get_width() - 20, 20))


def render_colored_hint(
    screen: pygame.Surface,
    font: pygame.font.Font,
    text: str,
    pos: Tuple[int, int],
    base_color: Tuple[int, int, int] = (200, 200, 200),
    key_color: Tuple[int, int, int] = (255, 255, 0),
) -> int:
    """
    Отображает подсказку с выделенными ключевыми словами цветом.

    Args:
        screen: Поверхность pygame для отрисовки
        font: Шрифт для отрисовки текста
        text: Текст подсказки
        pos: Позиция (x, y) для начала отрисовки
        base_color: Базовый цвет текста
        key_color: Цвет для ключевых слов

    Returns:
        Ширина отрисованного текста
    """
    words = text.split()
    x, y = pos
    key_words = ["Enter", "H", "M", "ESC", "↑", "↓", "0", "8"]

    for word in words:
        clean_word = word.rstrip(".,:!?")

        if clean_word in key_words:
            color = key_color
        else:
            color = base_color

        surf = font.render(word, True, color)
        screen.blit(surf, (x, y))
        x += surf.get_width() + font.size(" ")[0]

    return x - pos[0]


def draw_start_hint(screen: pygame.Surface, font: pygame.font.Font) -> None:
    """
    Отрисовывает подсказку для начала игры.

    Args:
        screen: Поверхность pygame для отрисовки
        font: Шрифт для отрисовки текста
    """
    text = "Для начала игры нажми ← или →"
    surf = font.render(text, True, (255, 255, 255))
    rect = surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
    screen.blit(surf, rect)


def draw_vector_legend(screen: pygame.Surface, font: pygame.font.Font) -> None:
    """
    Отображает легенду векторов траектории и прицеливания.

    Args:
        screen: Поверхность pygame для отрисовки
        font: Шрифт для отрисовки текста
    """
    legend_lines = [
        ("Траектория (зелёный)", "предсказанный путь мяча до платформы"),
        ("Пост-отскок (бирюзовый)", "путь после отскока от платформы"),
        (
            "Точка пересечения (красная точка)",
            "место падения мяча на платформу",
        ),
        ("Точка падения (жёлтая точка)", "точка приземления на платформу"),
        ("Вектор отскока (бирюзовый)", "угол отскока при текущей позиции"),
        ("Стрелки к блокам (зелёные)", "векторы прицеливания до всех блоков"),
        ("Целевой блок (красная стрелка)", "выбранный блок для атаки"),
    ]
    y = SCREEN_HEIGHT - len(legend_lines) * 16 - 10
    for color_name, desc in legend_lines:
        surf = font.render(f"  {color_name} — {desc}", True, (200, 200, 200))
        screen.blit(surf, (15, y))
        y += 16
