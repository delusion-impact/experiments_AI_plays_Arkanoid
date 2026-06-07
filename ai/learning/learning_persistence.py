"""
Mixin for model persistence (save/load/reset).
"""

import copy
import json
import os
import threading
from typing import Any, Dict, Optional


class LearningSystemPersistenceMixin:
    """Mixin with model persistence methods."""

    _model_lock: threading.RLock = threading.RLock()
    _last_save_time: float = 0.0
    SAVE_INTERVAL: float = 3.0

    def _load_model_async(self) -> None:
        loaded_data = None
        if os.path.exists(self.model_path):
            try:
                with open(self.model_path, "r", encoding="utf-8") as f:
                    loaded_data = json.load(f)
            except Exception as e:
                self.logger.error(f"Ошибка при загрузке модели: {e}")

        if loaded_data is not None:
            with self._model_lock:
                for key, value in loaded_data.items():
                    if key in self.learning_data:
                        self.learning_data[key] = value
            self.logger.info("Модель загружена успешно")

        self._load_ml_model()
        self._model_ready.set()

    def _load_ml_model(self) -> None:
        """Загружает RandomForestClassifier через joblib (бинарная сериализация)."""
        try:
            import joblib

            ml_path = self.model_path.replace(".json", "_ml.joblib")
            if os.path.exists(ml_path):
                self.learning_data["success_prediction_model"] = joblib.load(
                    ml_path
                )
                self.logger.info(f"ML-модель загружена из {ml_path}")
        except Exception as e:
            self.logger.debug(f"Joblib load skipped: {e}")

    def _save_ml_model(self) -> None:
        """Сохраняет RandomForestClassifier через joblib."""
        model = self.learning_data.get("success_prediction_model")
        if model is None:
            return
        try:
            import joblib

            ml_path = self.model_path.replace(".json", "_ml.joblib")
            joblib.dump(model, ml_path)
        except Exception as e:
            self.logger.debug(f"Joblib save skipped: {e}")

    def save_model(self) -> None:
        """Сохраняет модель в файл (не чаще SAVE_INTERVAL секунд)."""
        if not self._model_ready.is_set():
            return
        import time as _time

        now = _time.time()
        if now - self._last_save_time < self.SAVE_INTERVAL:
            return
        self._last_save_time = now

        with self._model_lock:
            try:
                save_data = copy.deepcopy(self.learning_data)
                save_data["success_prediction_model"] = None

                with open(self.model_path, "w", encoding="utf-8") as f:
                    json.dump(save_data, f, ensure_ascii=False, indent=2)
                self.logger.debug("Модель сохранена успешно")
            except Exception as e:
                self.logger.error(f"Ошибка при сохранении модели: {e}")

    def load_model(self) -> None:
        """Загружает модель из файла"""
        if os.path.exists(self.model_path):
            try:
                with open(self.model_path, "r", encoding="utf-8") as f:
                    loaded_data = json.load(f)

                for key, value in loaded_data.items():
                    if key in self.learning_data:
                        self.learning_data[key] = value

                self.logger.info("Модель загружена успешно")
            except Exception as e:
                self.logger.error(f"Ошибка при загрузке модели: {e}")

    def reset_learning_data(self) -> None:
        """Сбрасывает данные обучения"""
        self.learning_data = {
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
        }
        self.save_model()
