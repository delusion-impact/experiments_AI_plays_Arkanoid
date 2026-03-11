"""
Модуль расчета целевой позиции AIPlayer.

Этот файл сохраняет обратную совместимость - реэкспортирует классы из новых модулей.

Основная функциональность теперь находится в:
- ai/targeting/target_calculation.py - основные методы расчёта
- ai/targeting/target_fallback.py - fallback методы
"""

# Реэкспорт для обратной совместимости
from .targeting.target_calculation import AIPlayerTargetCalculationMixin
from .targeting.target_fallback import AIPlayerTargetFallbackMixin

__all__ = [
    "AIPlayerTargetCalculationMixin",
    "AIPlayerTargetFallbackMixin",
]
