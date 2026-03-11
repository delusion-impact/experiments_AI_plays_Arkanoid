"""
Adaptive / zone-based логика для движения платформы.

Целевой модуль для переноса методов, связанных с:
- расчётом зон и раннего предсказания
- установкой и сопровождением целевой позиции
"""


class PaddleMovementAdaptiveMixin:
    """
    Миксин для адаптивной логики:
    - _get_adaptive_early_zone_start
    - _set_new_target
    - _handle_fixed_target
    - логика работы с ZoneHandler / TargetTracker
    """

    # Реальная реализация остаётся в `paddle_movement.py` до фактического переноса.
    pass

