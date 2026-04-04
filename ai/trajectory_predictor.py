"""
Прокси модуль совместимости TrajectoryPredictor
Актуальная реализация находится в ai.trajectory.trajectory_predictor
Полная обратная совместимость сохранена
"""

from .trajectory.trajectory_predictor import TrajectoryPredictor, TrajectoryPoint

__all__ = ['TrajectoryPredictor', 'TrajectoryPoint']
