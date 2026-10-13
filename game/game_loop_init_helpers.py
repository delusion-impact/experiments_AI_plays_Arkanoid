"""
Helper functions for game initialization.
"""

from __future__ import annotations

import os
import sys
from typing import Any

import pygame  # pyright: ignore[reportMissingImports]

try:
    from .game_config import SCREEN_HEIGHT, SCREEN_WIDTH
    from .game_utils import resource_path
except ImportError:
    from game.game_utils import resource_path

    SCREEN_HEIGHT = 600
    SCREEN_WIDTH = 800


def render_loading_message(
    screen: pygame.Surface,
    text: str,
    font: pygame.font.Font,
) -> None:
    try:
        lines = [
            "Игра Арканоид — загрузка...",
            "",
            text,
        ]
        y_start = SCREEN_HEIGHT // 2 - 30
        screen.fill((10, 10, 30))
        for i, line in enumerate(lines):
            rendered = font.render(line, True, (180, 180, 200))
            rect = rendered.get_rect(
                center=(SCREEN_WIDTH // 2, y_start + i * 24)
            )
            screen.blit(rendered, rect)
        pygame.display.flip()
    except Exception:
        if not getattr(sys, "frozen", False):
            print("[WARNING] render_loading_message failed (non-critical)")


def load_background_music() -> None:
    try:
        music_path = resource_path("FVCK_AI.mp3")
        music_path = os.path.normpath(music_path)

        if os.path.exists(music_path):
            pygame.mixer.music.load(music_path)
            pygame.mixer.music.set_volume(0.3)
        else:
            if not getattr(sys, "frozen", False):
                alt_path = os.path.join(
                    os.path.dirname(
                        os.path.dirname(os.path.abspath(__file__))
                    ),
                    ".resources",
                    "FVCK_AI.mp3",
                )
                alt_path = os.path.normpath(alt_path)
                if os.path.exists(alt_path):
                    print(f"[DEBUG] Найден альтернативный путь: {alt_path}")
                    pygame.mixer.music.load(alt_path)
                    pygame.mixer.music.set_volume(0.3)
    except (pygame.error, FileNotFoundError, OSError) as e:
        if not getattr(sys, "frozen", False):
            print(f"[DEBUG] Не удалось загрузить фоновую музыку: {e}")


def start_background_music(
    sound_enabled: bool, settings_manager: Any = None
) -> None:
    music_on_start = True
    if settings_manager is not None:
        try:
            music_on_start = settings_manager.get_music_on_start()
        except Exception:
            music_on_start = True

    if sound_enabled and music_on_start:
        try:
            pygame.mixer.music.play(-1)
        except pygame.error:
            if not getattr(sys, "frozen", False):
                print("Не удалось запустить фоновую музыку")
