"""
Модуль предотвращения зацикливания AIPlayer - комбайнер миксинов.

Содержит методы для обнаружения и предотвращения зацикливания движений платформы,
а также отслеживания плавности движения.
"""

from .loop_detectors_movement import AIPlayerLoopDetectorsMovementMixin
from .loop_detectors_position import AIPlayerLoopDetectorsPositionMixin
from .loop_detectors_timeout import AIPlayerLoopDetectorsTimeoutMixin
from .loop_detectors_trajectory import AIPlayerLoopDetectorsTrajectoryMixin
from .loop_handlers_core import AIPlayerLoopHandlersCoreMixin
from .loop_handlers_fallback import AIPlayerLoopHandlersFallbackMixin
from .loop_tracking import AIPlayerLoopTrackingMixin


class AIPlayerLoopPreventionMixin(
    AIPlayerLoopTrackingMixin,
    AIPlayerLoopDetectorsMovementMixin,
    AIPlayerLoopDetectorsPositionMixin,
    AIPlayerLoopDetectorsTrajectoryMixin,
    AIPlayerLoopDetectorsTimeoutMixin,
    AIPlayerLoopHandlersCoreMixin,
    AIPlayerLoopHandlersFallbackMixin,
):
    """
    Миксин для методов предотвращения зацикливания AIPlayer.
    Объединяет все под-миксины: трекинг, детекторы, обработчики.
    """
