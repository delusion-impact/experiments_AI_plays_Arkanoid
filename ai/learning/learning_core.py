"""
Модуль основной логики обучения AI.
Содержит класс LearningSystem с методами обучения, предсказания и адаптации.
"""

import os
import threading
from typing import Any, Dict, Optional

from ..platform_utils import get_ai_directory

from .learning_persistence import LearningSystemPersistenceMixin
from .learning_strategy import LearningSystemStrategyMixin
from .learning_trajectory import LearningSystemTrajectoryMixin
from .learning_ml_model import LearningSystemMLModelMixin
from .learning_paddle import LearningSystemPaddleMixin
from .learning_prompts import LearningSystemPromptsMixin
from .learning_stats import LearningSystemStatsMixin


class LearningSystem(
    LearningSystemPersistenceMixin,
    LearningSystemStrategyMixin,
    LearningSystemTrajectoryMixin,
    LearningSystemMLModelMixin,
    LearningSystemPaddleMixin,
    LearningSystemPromptsMixin,
    LearningSystemStatsMixin,
):
    """Система обучения для AI"""

    def __init__(self, model_path: Optional[str] = None):
        from ..logging_config import get_logger

        self.logger = get_logger(__name__)

        if model_path is None:
            ai_dir = get_ai_directory()
            models_dir = os.path.join(ai_dir, "models")
            model_path = os.path.join(models_dir, "ai_model.json")

        self.model_path = model_path
        self.learning_data: Dict[str, Any] = {
            "strategy_weights": {
                "aggressive": 0.5,
                "conservative": 0.5,
                "precision": 0.5,
                "speed": 0.5,
            },
            "position_preferences": {},
            "trajectory_patterns": {},
            "success_factors": {},
            "historical_performance": [],
            "learning_stats": {
                "total_learning_iterations": 0,
                "successful_adaptations": 0,
                "failed_adaptations": 0,
                "average_improvement": 0.0,
            },
            "success_prediction_model": None,
            "paddle_speed_factors": {},
            "user_prompt_destruction_control": "",
        }

        try:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        except (OSError, PermissionError) as e:
            print(
                f"Предупреждение: не удалось создать каталог модели {os.path.dirname(self.model_path)}: {e}"
            )
            self.model_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "..",
                "models",
                "ai_model.json",
            )
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)

        self._model_ready = threading.Event()
        threading.Thread(target=self._load_model_async, daemon=True).start()
