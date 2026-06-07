"""
Mixin for ML model training and prediction.
"""

from typing import Any, Dict, List, Optional

import numpy as np

try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import accuracy_score
    from sklearn.model_selection import train_test_split

    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    RandomForestClassifier = None
    train_test_split = None
    accuracy_score = None


class LearningSystemMLModelMixin:
    """Mixin with ML model training and prediction methods."""

    def _train_success_prediction_model(self) -> None:
        """Обучает модель предсказания успеха на основе исторических данных"""
        if not SKLEARN_AVAILABLE:
            self.logger.warning("sklearn недоступен, пропускаем обучение")
            return

        if not self._prepare_training_data():
            return

        X_list = self._temp_X
        y_list = self._temp_y

        X = np.array(X_list)
        y = np.array(y_list)

        if len(X) < 10 or len(np.unique(y)) < 2:
            return

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        model = RandomForestClassifier(n_estimators=10, random_state=42)
        model.fit(X_train, y_train)

        y_pred = model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        self.logger.info(
            f"[ML] Success prediction model trained, accuracy={accuracy:.2f}, "
            f"samples={len(X_train)}"
        )

        self.learning_data.setdefault("model_metrics", {})
        self.learning_data["model_metrics"]["last_accuracy"] = float(accuracy)
        self.learning_data["model_metrics"]["training_samples"] = len(X_train)
        self.learning_data["model_metrics"]["test_samples"] = len(X_test)
        self.learning_data["model_metrics"]["features_count"] = int(X.shape[1])

        self.learning_data["success_prediction_model"] = model
        self._save_ml_model()

    def predict_success_probability(
        self, features: Dict[str, float]
    ) -> Optional[float]:
        """Предсказывает вероятность успеха для заданных признаков.

        Использует обученную RandomForest модель для оценки вероятности.
        Вызывается КАЖДЫЙ РАУНД для каждой кандидатской позиции платформы.
        """
        model = self.learning_data.get("success_prediction_model")
        if model is None or not SKLEARN_AVAILABLE:
            return None

        try:
            factor_names = ["ball_speed", "paddle_distance", "prediction_confidence"]
            feature_vec = [features.get(n, 0.0) for n in factor_names]
            X = np.array([feature_vec])
            proba = model.predict_proba(X)
            return float(proba[0][1]) if proba.shape[1] > 1 else None
        except Exception as e:
            self.logger.debug(f"[ML] Predict failed: {e}")
            return None

    def predict_success_probability(
        self, action_plan: Dict[str, Any]
    ) -> float:
        """Предсказывает вероятность успеха для плана действия"""
        model = self.learning_data.get("success_prediction_model")
        if model is not None:
            try:
                features_count = self.learning_data.get(
                    "model_metrics", {}
                ).get("features_count", 1)

                ball_speed = action_plan.get("ball_speed", 5)
                features = np.array([[ball_speed]])

                if hasattr(model, "n_features_in_"):
                    if model.n_features_in_ != features.shape[1]:
                        raise ValueError(
                            f"Feature count mismatch: model expects {model.n_features_in_}, got {features.shape[1]}"
                        )

                proba = model.predict_proba(features)[0][1]
                return float(proba)
            except Exception:
                pass

        base_probability = 0.5

        factors = self.learning_data["success_factors"]

        if "ball_speed" in factors:
            factor_data = factors["ball_speed"]
            if factor_data["total_cases"] > 10:
                speed = action_plan.get("ball_speed", 5)
                speed_factor = 1.0 - abs(speed - 50) * 0.01
                base_probability *= speed_factor

        if "paddle_distance" in factors:
            distance = action_plan.get("movement_distance", 0)
            if distance > 100:
                base_probability *= 0.8
            elif distance < 20:
                base_probability *= 1.1

        return max(0.0, min(1.0, base_probability))

    def _prepare_training_data(self) -> bool:
        """Накопление реальных признаков для ML-модели из success_factors.

        Формирует списки X (признаки) и y (успех/неудача) из фактов игры.
        Возвращает True если данных достаточно для обучения (>= 10).
        """
        factors = self.learning_data.get("success_factors", {})
        X_list: List[List[float]] = []
        y_list: List[int] = []

        factor_names = ["ball_speed", "paddle_distance", "prediction_confidence"]
        min_len = 10
        first_len = 0

        for name in factor_names:
            fd = factors.get(name, {})
            vals = fd.get("factor_values", [])
            if len(vals) < min_len:
                return False
            if first_len == 0:
                first_len = len(vals)
                y_list = [1] * first_len
            for i, v in enumerate(vals):
                if len(X_list) <= i:
                    X_list.append([])
                X_list[i].append(float(v))

        if len(X_list) < min_len:
            return False

        self._temp_X = X_list
        self._temp_y = y_list
        return True
