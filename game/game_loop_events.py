"""
Модуль обработки событий игры для PyGameBall.py.

Содержит функции для обработки событий клавиатуры, мыши и системных событий.
"""

import pygame  # pyright: ignore[reportMissingImports]
from typing import Tuple


def process_keyboard_events(
    events: list,
) -> Tuple[bool, bool, bool, bool]:
    """
    Обрабатывает события клавиатуры в игровом цикле.
    В авторежиме обрабатываются ESC, QUIT и M (музыка) для выхода и управления звуком.

    Args:
        events: Список событий pygame.

    Returns:
        Tuple: (running, exit_game, toggle_music, user_flag_undesirable)
        running: Продолжать ли игровой цикл
        exit_game: Выход из игры
        toggle_music: Была ли нажата клавиша переключения музыки
        user_flag_undesirable: Флаг от пользователя (Space) о нежелательном поведении
    """
    running = True
    exit_game = False
    toggle_music = False
    user_flag_undesirable = False

    for event in events:
        if event.type == pygame.QUIT:
            # QUIT всегда закрывает приложение немедленно
            running = False
            exit_game = True
            break  # Выходим из игрового цикла
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                # ESC всегда закрывает приложение немедленно
                running = False
                exit_game = True
                break  # Выходим из игрового цикла
            elif event.key == pygame.K_m:
                # M переключает музыку (временное переключение, не меняет настройки)
                toggle_music = True
            elif event.key == pygame.K_SPACE:
                # Space — флаг от пользователя: "сейчас происходит нежелательное поведение"
                user_flag_undesirable = True

    return running, exit_game, toggle_music, user_flag_undesirable
