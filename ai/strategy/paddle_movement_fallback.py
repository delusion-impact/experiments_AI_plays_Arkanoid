"""
Fallback и логика предотвращения зацикливания для движения платформы.

Целевой модуль для переноса методов:
- _handle_lost_ball
- _fallback_movement
- _detect_loop_pattern / _change_strategy_if_looping / _apply_alternative_strategy
"""


class PaddleMovementFallbackMixin:
    """
    Миксин для fallback-движения и анти-луп логики.
    Реализация пока остаётся в `paddle_movement.py` до поэтапного переноса.
    """

    pass

