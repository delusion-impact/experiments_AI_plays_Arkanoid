"""
Learning module for AI player.
Contains core learning logic, analysis, and user interface.
"""

from ai.learning.learning_core import LearningSystem
from ai.learning.learning_analysis import cluster_trajectories
from ai.learning.learning_interface import (
    generate_behavior_prompt,
    get_strategy_recommendation,
)

__all__ = [
    'LearningSystem',
    'cluster_trajectories',
    'generate_behavior_prompt',
    'get_strategy_recommendation',
]
