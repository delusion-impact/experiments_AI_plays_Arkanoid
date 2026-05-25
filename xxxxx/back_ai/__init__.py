"""
AI-система для авторежима игры Арканоид

Этот пакет содержит компоненты системы машинного обучения
для улучшения авторежима игры.

⚠️ Важно: Импортируйте классы напрямую из соответствующих модулей
чтобы избежать циклических зависимостей при загрузке пакета.
"""

__version__ = "1.0.0"
__author__ = "AI System Developer"

# Обратная совместимость после удаления прокси-файлов
try:
    from .positioning.position_optimizer import PositionOptimizer
    from .trajectory.trajectory_predictor import TrajectoryPredictor
except ImportError:
    PositionOptimizer = None
    TrajectoryPredictor = None

__all__ = ["PositionOptimizer", "TrajectoryPredictor"]
