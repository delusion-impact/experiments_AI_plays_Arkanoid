"""
Модуль для прицеливания и выбора целей.

Содержит классы для:
- Выбора целевых кирпичей
- Расчет позиций для прицеливания
- Анализ траекторий для попадания
- Основную логику наведения (targeting_main)
- Вычисления целей (targeting_calculation)
- Расчёт целевой позиции (target_calculation)
- Fallback расчёт позиции (target_fallback)
"""

from .target_selector import TargetSelector
from .position_calculator import PositionCalculator
from .targeting_main import AIPlayerTargetingMixin
from .targeting_calculation import AIPlayerTargetingCalculationMixin
from .target_calculation import AIPlayerTargetCalculationMixin
from .target_fallback import AIPlayerTargetFallbackMixin

__all__ = [
    "TargetSelector",
    "PositionCalculator",
    "AIPlayerTargetingMixin",
    "AIPlayerTargetingCalculationMixin",
    "AIPlayerTargetCalculationMixin",
    "AIPlayerTargetFallbackMixin",
]
