"""
Функции отрисовки для игры Арканоид.
"""

from __future__ import annotations

from typing import List, Tuple, Optional, TYPE_CHECKING
import pygame  # pyright: ignore[reportMissingImports]

if TYPE_CHECKING:
    from ai.ai_player import AIPlayer

# ✅ Глобальный счётчик для отладочного вывода раз в 5 секунд
_HUD_DEBUG_LAST_OUTPUT = 0.0

try:
    from .game_config import (
        BRICK_COLS,
        BRICK_COLORS,
        BRICK_BORDER_COLOR,
        SCREEN_WIDTH,
        SCREEN_HEIGHT,
        BALL_SIZE,
    )
    from .game_models import Ball
except ImportError:
    from game.game_config import (
        BRICK_COLS,
        BRICK_COLORS,
        BRICK_BORDER_COLOR,
        SCREEN_WIDTH,
        SCREEN_HEIGHT,
        BALL_SIZE,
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
    # ✅ ГАРАНТИРОВАННЫЙ ВЫВОД ВСЕХ МЕТРИК
    game_value = 0

    import time

    global _HUD_DEBUG_LAST_OUTPUT

    current_time = time.time()

    if ai_player is not None:
        # learning убран по запросу пользователя — learning_progress не даёт
        # полезной информации о реальном качестве игры. Исторические данные
        # обучения сохраняются в sklearn-модели независимо от этого счетчика.
        # learning_value = 0.0
        # try:
        #     if hasattr(ai_player, "performance_metrics") and isinstance(
        #         ai_player.performance_metrics, dict
        #     ):
        #         learning_value = ai_player.performance_metrics.get(
        #             "learning_progress", 0.0
        #         )
        #     else:
        #         learning_value = 0.0
        # except Exception:
        #     learning_value = 0.0

        # ✅ GAME метрика
        try:
            if hasattr(ai_player, "performance_metrics") and isinstance(
                ai_player.performance_metrics, dict
            ):
                game_session = ai_player.performance_metrics.get(
                    "game_session_counter", 1
                )
                game_value = game_session
        except Exception:
            game_value = 1

        # ✅ Отладочный вывод для диагностики
        # ✅ Храним предыдущее значение отдельно чтобы избежать ошибки глобального объявления
        if not hasattr(draw_hud, "_last_logged_game"):
            draw_hud._last_logged_game = -1
            draw_hud._last_log_time = 0.0

        # ✅ Лог всегда выводится при изменении номера игры + каждые 5 секунд
        force_output = draw_hud._last_logged_game != game_value

        if force_output or current_time - draw_hud._last_log_time > 5.0:
            # ✅ Отладочный вывод отключен по запросу пользователя
            # print(
            #     f"[HUD DEBUG] LEARNING: {learning_value} VS LEARNING HUD: {learning_value}   GAME SESSION: {game_session} VS GAME HUD: {game_value}",
            #     flush=True,
            # )
            draw_hud._last_log_time = current_time
            draw_hud._last_logged_game = game_value

    # ✅ ЕДИНАЯ СТРОКА HUD
    speed_display = ball.get_speed()

    # ✅ ИСПРАВЛЕНО: Если есть AI - берем актуальную скорость из него
    if ai_player is not None:
        if hasattr(ai_player, "performance_metrics") and isinstance(
            ai_player.performance_metrics, dict
        ):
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

        # BEST: метрика эффективности MetricB (0-100), отображается как current/100
        current_eff = 0.0
        try:
            if hasattr(ai_player, "performance_metrics") and isinstance(ai_player.performance_metrics, dict):
                current_eff = ai_player.performance_metrics.get("current_efficiency", 0.0)
        except Exception:
            pass
        best_display = f"{current_eff:.0f}/100"

        hud_parts.extend(
            [
                f"games: {game_value}",
                f"best: {best_display}",
                f"intercept: {intercept_value:.0%}",
                # learning убран по запросу пользователя — польза от этого счетчика неочевидна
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



