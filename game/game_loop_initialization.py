"""
Модуль инициализации игры для PyGameBall.py (комбайнер).

Перенаправляет все импорты в game_loop_init_core для обратной
совместимости.
"""

from __future__ import annotations

from typing import Any, Optional, Tuple

import pygame  # pyright: ignore[reportMissingImports]

from .game_loop_init_core import (  # noqa: F401
    create_ai_player_system,
    finalize_game_setup,
    init_pygame_and_display,
    initialize_game_objects,
    initialize_game_variables,
    initialize_managers,
    initialize_pygame,
    save_training_data_on_exit,
    setup_ai_player_for_training,
    setup_logging,
)
from .game_loop_init_helpers import (  # noqa: F401
    load_background_music,
    render_loading_message,
    start_background_music,
)
