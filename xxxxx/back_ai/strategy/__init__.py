"""
Модуль для стратегий движения платформы.

Содержит классы для:
- Основной логики движения платформы
- Обработки зон (bricks zone, separation zone)
- Отслеживания целевой позиции
- Миксины для разделения логики (fallback, validation, adaptive, core)
"""

from .paddle_fixed import PaddleFixedTargetHandler
from .paddle_movement import PaddleMovementStrategy
from .paddle_movement_adaptive import PaddleMovementAdaptiveMixin

# Миксины для расширенной функциональности
from .paddle_movement_fallback import PaddleMovementFallbackMixin
from .paddle_movement_validation import PaddleMovementValidationMixin

# Новые модули для рефакторинга
from .paddle_target import PaddleTargetSetter
from .target_tracker import TargetTracker
from .zone_handler import ZoneHandler

__all__ = [
    "PaddleMovementStrategy",
    "ZoneHandler",
    "TargetTracker",
    "PaddleMovementFallbackMixin",
    "PaddleMovementValidationMixin",
    "PaddleMovementAdaptiveMixin",
    "PaddleTargetSetter",
    "PaddleFixedTargetHandler",
]
