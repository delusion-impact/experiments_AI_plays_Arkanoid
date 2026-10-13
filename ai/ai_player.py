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
from .ai_player_target_calculation import AIPlayerTargetCalculationMixin
from .ai_player_utils import AIPlayerUtilsMixin
from .positioning.positioning_main import PositioningMainMixin
from .positioning.positioning_optimization import PositioningOptimizationMixin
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
    def _force_target_brick_from_coordinates(self, landing_x: float) -> float:
        """Форсированный расчёт позиции по ближайшему кирпичу.

        Args:
            landing_x: Предсказанная X-координата приземления мяча.

        Returns:
            Оптимальная позиция платформы в пикселях (не None).
        """
        if (
            not self.current_game_state
            or not self.current_game_state.remaining_bricks
        ):
            return float(
                "inf"
            )  # Возвращаем inf вместо None для форсированного расчёта

        bricks = list(self.current_game_state.remaining_bricks)
        closest_brick = min(
            bricks,
            key=lambda b: (abs(getattr(b, "x", 0) - landing_x),),
        )

        brick_center_x = (
            getattr(closest_brick, "x", 0)
            + getattr(closest_brick, "width", 60) / 2
        )

        paddle_half_width = self.paddle_width / 2
        dx = brick_center_x - landing_x
        required_offset = max(-1.5, min(1.5, dx / (paddle_half_width * 1.5)))

        return float(landing_x - (required_offset * paddle_half_width))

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
