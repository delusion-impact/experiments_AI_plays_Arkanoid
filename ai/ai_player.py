"""
Основной класс AIPlayer для управления авторежимом игры Арканоид.
"""

from .ai_player_cache import AIPlayerCacheMixin
from .ai_player_debug_visualization import AIPlayerDebugVisualizationMixin
from .ai_player_fallback import AIPlayerFallbackMixin
from .ai_player_init import AIPlayerInitMixin
from .ai_player_learning import AIPlayerLearningMixin
from .ai_player_loop_prevention import AIPlayerLoopPreventionMixin
from .ai_player_main_init import AIPlayerMainInitMixin
from .ai_player_main_loop import AIPlayerMainLoopMixin
from .ai_player_metrics import AIPlayerMetricsMixin
from .ai_player_movement import AIPlayerMovementMixin
from .ai_player_movement_helpers import AIPlayerMovementHelpersMixin
from .ai_player_reset import AIPlayerResetMixin
from .ai_player_state import AIPlayerStateMixin
from .positioning.positioning_main import PositioningMainMixin
from .positioning.positioning_optimization import PositioningOptimizationMixin
from .ai_player_target_calculation import AIPlayerTargetCalculationMixin
from .ai_player_utils import AIPlayerUtilsMixin
from .targeting.target_fallback import AIPlayerTargetFallbackMixin
from .targeting.targeting_calculation import AIPlayerTargetingCalculationMixin
from .targeting.targeting_main import AIPlayerTargetingMixin


class AIPlayer(
    AIPlayerLearningMixin,
    AIPlayerMetricsMixin,
    AIPlayerInitMixin,
    AIPlayerUtilsMixin,
    AIPlayerCacheMixin,
    AIPlayerTargetCalculationMixin,
    AIPlayerTargetFallbackMixin,
    AIPlayerLoopPreventionMixin,
    AIPlayerFallbackMixin,
    AIPlayerMovementHelpersMixin,
    AIPlayerStateMixin,
    AIPlayerTargetingMixin,
    AIPlayerTargetingCalculationMixin,
    AIPlayerMainInitMixin,
    AIPlayerMainLoopMixin,
    PositioningMainMixin,
    PositioningOptimizationMixin,
    AIPlayerMovementMixin,
    AIPlayerDebugVisualizationMixin,
    AIPlayerResetMixin,
):
    """
    Основной класс AIPlayer для управления авторежимом.

    Координирует работу всех компонентов AI системы:
    - TrajectoryPredictor для предсказания траектории мяча
    - PositionOptimizer для поиска оптимальной позиции платформы
    - LearningSystem для обучения на основе опыта
    - PerformanceLogger для логирования и аналитики
    """

    # __init__ and all _init_* methods are now in AIPlayerMainInitMixin
    # (ai_player_main_init.py)

    # _log_paddle_movement, _apply_movement_strategy, on_ball_lost,
    # get_optimal_paddle_position, get_adjusted_paddle_speed are now in
    # AIPlayerMainLoopMixin (ai_player_main_loop.py)

    # _reset_game_state_trackers, learn_from_result, get_optimal_ball_speed,
    # update_training_stats, get_optimal_paddle_speed_multiplier — унаследованы
    # от AIPlayerLearningMixin (ai_player_learning.py)
