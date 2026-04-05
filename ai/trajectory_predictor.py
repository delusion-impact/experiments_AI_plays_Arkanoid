"""
Обратная совместимость: прокси модуль для старых импортов
Этот файл будет удален после обновления всех импортов в проекте
"""

from ai.trajectory.trajectory_prediction import TrajectoryPredictor

__all__ = ["TrajectoryPredictor"]
