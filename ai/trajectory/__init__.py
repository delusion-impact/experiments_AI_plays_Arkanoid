"""
Trajectory prediction module for AI player.
Contains trajectory prediction, bounce calculations, and caching.
"""

from .trajectory_bounce import BounceCalculator, WallBounceHandler
from .trajectory_cache import (
    TrajectoryCache,
    create_after_bounce_cache_key,
    create_cache_key,
    create_intersection_cache_key,
)
from .trajectory_evaluation import TrajectoryEvaluator
from .trajectory_prediction import TrajectoryPredictor
from .trajectory_simulation import TrajectorySimulator

__all__ = [
    "TrajectoryPredictor",
    "TrajectoryCache",
    "TrajectorySimulator",
    "BounceCalculator",
    "WallBounceHandler",
    "TrajectoryEvaluator",
    "create_cache_key",
    "create_intersection_cache_key",
    "create_after_bounce_cache_key",
]
