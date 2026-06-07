"""
Adaptive / zone-based logic for paddle movement (facade).
Re-exports all classes from sub-modules.
"""

from .paddle_constants import *
from .paddle_fixed_target_handler import PaddleFixedTargetHandlerMixin
from .paddle_target_setter import PaddleTargetSetterMixin


class PaddleMovementAdaptiveMixin(
    PaddleTargetSetterMixin,
    PaddleFixedTargetHandlerMixin,
):
    """
    Миксин для адаптивной логики:
    - _set_new_target (унаследовано от PaddleTargetSetterMixin)
    - _handle_fixed_target (унаследовано от PaddleFixedTargetHandlerMixin)
    """

    pass
