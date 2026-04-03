"""
Модуль первой части методов выбора целей для AIPlayer.

Содержит методы для поиска оптимального угла удара и анализа траекторий.
"""

from .ai_player_protocol import AIPlayerProtocol


class AIPlayerTargetSelectionPart1Mixin(AIPlayerProtocol):
    """
    Миксин для первой части методов выбора целей.
    Добавляет методы поиска оптимального угла удара и анализа траекторий.
    """
