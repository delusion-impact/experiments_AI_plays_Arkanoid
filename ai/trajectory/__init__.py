"""
Trajectory prediction module for AI player.
Contains trajectory prediction, bounce calculations, and caching.
"""

from ai.trajectory.trajectory_bounce import BounceCalculator, WallBounceHandler
from ai.trajectory.trajectory_cache import (TrajectoryCache,
                                            create_after_bounce_cache_key,
                                            create_cache_key,
                                            create_intersection_cache_key)
from ai.trajectory.trajectory_evaluation import (AdaptiveTrajectoryGetter,
                                                 TrajectoryEvaluator)
from ai.trajectory.trajectory_prediction import TrajectoryPredictor
from ai.trajectory.trajectory_simulation import TrajectorySimulator

__all__ = [
    "TrajectoryPredictor",
    "TrajectoryCache",
    "TrajectorySimulator",
    "BounceCalculator",
    "WallBounceHandler",
    "TrajectoryEvaluator",
    "AdaptiveTrajectoryGetter",
    "create_cache_key",
    "create_intersection_cache_key",
    "create_after_bounce_cache_key",
]
