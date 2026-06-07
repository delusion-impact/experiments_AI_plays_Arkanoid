"""
Модуль обработки событий игры для PyGameBall.py.

Содержит функции для обработки событий клавиатуры, мыши и системных событий.
"""

import pygame  # pyright: ignore[reportMissingImports]
from typing import Tuple

from game.game_state_container import game_state


def process_keyboard_events(
    events: list,
) -> Tuple[bool, bool, bool, bool]:
    """
    Обрабатывает события клавиатуры в игровом цикле.
    В авторежиме обрабатываются ESC, QUIT, M (музыка),
    CTRL (векторы/траектория) и Space (диагностика).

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
            running = False
            exit_game = True
            break
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
                exit_game = True
                break
            elif event.key == pygame.K_m:
                toggle_music = True
            elif event.key == pygame.K_SPACE:
                user_flag_undesirable = True
            elif event.key in (pygame.K_LCTRL, pygame.K_RCTRL):
                game_state.game.show_vectors = not game_state.game.show_vectors
                import logging
                logging.getLogger(__name__).info(
                    f"[VECTORS] Показ векторов и траектории: "
                    f"{'ВКЛ' if game_state.game.show_vectors else 'ВЫКЛ'}"
                )

    return running, exit_game, toggle_music, user_flag_undesirable
