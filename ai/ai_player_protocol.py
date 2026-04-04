"""
Protocol для типизации миксинов AIPlayer.

Определяет атрибуты, которые миксины ожидают от основного класса AIPlayer.
Исправляет ошибки mypy [attr-defined] при проверке типов.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Protocol

if TYPE_CHECKING:
    from .ai_player_models import SeparationZoneTracker, TargetingSystem
    from .config import AIConfig
    from .game_state import GameState


class AIPlayerProtocol(Protocol):
    """
    Протокол с атрибутами, используемыми миксинами AIPlayer.
    AIPlayer реализует этот протокол через множественное наследование.
    """

    # Логирование
    _logger: logging.Logger

    # Размеры экрана
    screen_width: int
    screen_height: int

    # Конфигурация
    config: "AIConfig"

    # Состояние игры
    current_game_state: Optional["GameState"]

    # Метрики и статистика
    performance_metrics: Dict[str, Any]
    current_game_stats: Dict[str, Any]
    session_metrics: List[Dict[str, Any]]
    session_counter: int

    # Системы
    targeting_system: "TargetingSystem"
    separation_zone_tracker: "SeparationZoneTracker"
    learning_system: Any  # LearningSystem или LazyLearningSystem

    # Параметры платформы
    paddle_width: int

    # Компоненты системы
    trajectory_predictor: Any
    position_optimizer: Any
    performance_logger: Any
    target_selector: Any
    position_calculator: Any
    zone_handler: Any
    target_tracker: Any
    smoothness_system: Dict[str, Any]
    training_parameters: Dict[str, Any]
    empty_bounce_tracker: Dict[str, Any]

    # Опциональные компоненты
    performance_monitor: Any
    paddle_movement_strategy: Any
    is_active: bool
    debug_mode: bool
    loop_prevention_system: Dict[str, Any]
    _brick_map_cache: Optional[tuple]
    _brick_cache_stats: Dict[str, int]
