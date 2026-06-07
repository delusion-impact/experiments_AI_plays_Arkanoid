"""
Модуль основной логики обучения AI.
Содержит класс LearningSystem с методами обучения, предсказания и адаптации.
"""

import copy
import json
import math
import os
import sys
import threading
from typing import Any, Dict, List, Optional

import numpy as np

from ..platform_utils import _extract_bundled_ai_files, is_frozen

# Условный импорт sklearn для работы без ML библиотек
try:
    from sklearn.cluster import KMeans
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import accuracy_score
    from sklearn.model_selection import train_test_split

    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    KMeans = None
    RandomForestClassifier = None
    train_test_split = None
    accuracy_score = None


def get_ai_directory() -> str:
    """
    Определяет каталог для AI файлов (логи и модели).
    Для разработки: ai в корне проекта
    Для exe: каталог установки Windows или директория exe файла
    """
    if not is_frozen():
        current_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
        ai_dir = os.path.join(current_dir, "ai")
        return ai_dir

    try:
        localappdata = os.environ.get("LOCALAPPDATA")
        if localappdata:
            game_dir = os.path.join(localappdata, "Games", "Arkanoid")
            ai_dir = os.path.join(game_dir, "ai")
            try:
                os.makedirs(ai_dir, exist_ok=True)
            except (OSError, PermissionError):
                pass
            _extract_bundled_ai_files(ai_dir)
            return ai_dir
    except (OSError, TypeError, ValueError):
        pass

    exe_dir = os.path.dirname(sys.executable)
    ai_dir = os.path.join(exe_dir, "ai")
    try:
        os.makedirs(ai_dir, exist_ok=True)
    except (OSError, PermissionError):
        pass
    _extract_bundled_ai_files(ai_dir)
    return ai_dir


class LearningSystem:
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

        # Попытка загрузить ML-модель через joblib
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

    def update_strategy(self, action_result: Dict[str, Any]) -> None:
        """Обновляет стратегию на основе результата действия"""
        if not isinstance(action_result, dict):
            raise ValueError("action_result должен быть словарем")

        if not action_result:
            raise ValueError("action_result не может быть пустым")

        success = action_result.get("success", False)
        action_type = action_result.get("action_type", "unknown")
        confidence = action_result.get("confidence", 0.5)
        game_state_before = action_result.get("game_state_before")
        game_state_after = action_result.get("game_state_after")

        if success:
            self._reinforce_successful_strategy(action_result)
        else:
            self._penalize_failed_strategy(action_result)

        if game_state_before and game_state_after:
            self._update_position_preferences(
                game_state_before, game_state_after, success
            )

        if "trajectory_prediction" in action_result:
            self._analyze_trajectory_pattern(
                action_result["trajectory_prediction"], success
            )

        self._update_success_factors(action_result)
        self._update_learning_stats(success)

        learning_stats = self.learning_data.get("learning_stats", {})
        if isinstance(learning_stats, dict):
            total_iterations = learning_stats.get(
                "total_learning_iterations", 0
            )
            if total_iterations % 100 == 0:
                self._train_success_prediction_model()

        self.save_model()

    def _reinforce_successful_strategy(
        self, action_result: Dict[str, Any]
    ) -> None:
        """Усиливает успешную стратегию"""
        confidence = action_result.get("confidence", 0.5)
        reinforcement_factor = 0.1 * confidence

        strategy_type = self._determine_strategy_type(action_result)

        if strategy_type in self.learning_data["strategy_weights"]:
            current_weight = self.learning_data["strategy_weights"][
                strategy_type
            ]
            self.learning_data["strategy_weights"][strategy_type] = min(
                1.0, current_weight + reinforcement_factor
            )

    def _penalize_failed_strategy(self, action_result: Dict[str, Any]) -> None:
        """Наказывает неуспешную стратегию"""
        confidence = action_result.get("confidence", 0.5)
        # ✅ ИСПРАВЛЕНО: Переработка системы подкрепления
        # Ранее был только мягкий штраф 0.05
        # Теперь при пропуске мяча применяется жёсткий запрет паттерна
        is_ball_loss = action_result.get("is_ball_loss", False)

        if is_ball_loss:
            # ✅ Жёсткий запрет: при пропуске мяча штраф 1.0 - полностью обнуляем вес стратегии
            penalty_factor = 1.0
            self.logger.warning(
                f"[HARD PENALTY] Пропуск мяча! Жёсткий запрет паттерна поведения"
            )
        else:
            # Обычные ошибки остаются с мягким штрафом
            penalty_factor = 0.05 * confidence

        trajectory_data = action_result.get("trajectory_prediction")
        if trajectory_data and trajectory_data.get("intersection_point"):
            intersection = trajectory_data["intersection_point"]
            ball_pos = action_result.get("game_state_before", {}).get(
                "ball_position", None
            )

            if ball_pos and intersection:
                intersection_x = (
                    intersection.x
                    if hasattr(intersection, "x")
                    else (
                        intersection.get("x", 0)
                        if isinstance(intersection, dict)
                        else 0
                    )
                )
                ball_pos_x = (
                    ball_pos.x
                    if hasattr(ball_pos, "x")
                    else (
                        ball_pos.get("x", 0)
                        if isinstance(ball_pos, dict)
                        else 0
                    )
                )

                if abs(intersection_x - ball_pos_x) < 10:
                    penalty_factor *= 2.0

        strategy_type = self._determine_strategy_type(action_result)

        if strategy_type in self.learning_data["strategy_weights"]:
            current_weight = self.learning_data["strategy_weights"][
                strategy_type
            ]
            self.learning_data["strategy_weights"][strategy_type] = max(
                0.0, current_weight - penalty_factor
            )

    def _determine_strategy_type(self, action_result: Dict[str, Any]) -> str:
        """Определяет тип стратегии на основе результата действия"""
        action_type = action_result.get("action_type", "")
        movement_distance = action_result.get("movement_distance", 0)
        time_taken = action_result.get("time_taken", 1.0)

        if movement_distance > 50:
            if time_taken < 0.1:
                return "aggressive"
            else:
                return "speed"
        elif movement_distance < 10:
            return "precision"
        else:
            return "conservative"

    def _update_position_preferences(
        self,
        state_before: Dict[str, Any],
        state_after: Dict[str, Any],
        success: bool,
    ) -> None:
        """Обновляет предпочтения позиций платформы"""
        paddle_x_before = state_before.get("paddle_position", {}).get("x", 0)
        paddle_x_after = state_after.get("paddle_position", {}).get("x", 0)

        position_segment = int(paddle_x_before / 80)

        if position_segment not in self.learning_data["position_preferences"]:
            self.learning_data["position_preferences"][position_segment] = {
                "success_count": 0,
                "total_count": 0,
                "success_rate": 0.0,
            }

        pref = self.learning_data["position_preferences"][position_segment]
        pref["total_count"] += 1

        if success:
            pref["success_count"] += 1

        pref["success_rate"] = pref["success_count"] / pref["total_count"]

    def _analyze_trajectory_pattern(
        self, trajectory_data: Optional[Dict[str, Any]], success: bool
    ) -> None:
        """Анализирует паттерны траекторий"""
        if trajectory_data is None:
            return

        predicted_points = trajectory_data.get("predicted_points", [])
        actual_points = trajectory_data.get("actual_points", [])

        if not predicted_points:
            return

        pattern_key = self._create_trajectory_pattern_key(predicted_points[:3])

        if pattern_key not in self.learning_data["trajectory_patterns"]:
            self.learning_data["trajectory_patterns"][pattern_key] = {
                "accuracy_scores": [],
                "success_rates": [],
                "pattern_frequency": 0,
            }

        pattern = self.learning_data["trajectory_patterns"][pattern_key]
        pattern["pattern_frequency"] += 1

        if actual_points:
            accuracy = self._calculate_trajectory_accuracy(
                predicted_points, actual_points
            )
            pattern["accuracy_scores"].append(accuracy)
            pattern["success_rates"].append(1.0 if success else 0.0)

            if len(pattern["accuracy_scores"]) > 100:
                pattern["accuracy_scores"] = pattern["accuracy_scores"][-50:]
                pattern["success_rates"] = pattern["success_rates"][-50:]

    def _calculate_trajectory_accuracy(
        self, predicted: List[Dict], actual: List[Dict]
    ) -> float:
        """Рассчитывает точность предсказания траектории"""
        if len(predicted) != len(actual):
            min_len = min(len(predicted), len(actual))
            predicted = predicted[:min_len]
            actual = actual[:min_len]

        if not predicted:
            return 0.0

        total_distance_error = 0.0
        for pred_point, actual_point in zip(predicted, actual):
            pred_x, pred_y = pred_point.get("x", 0), pred_point.get("y", 0)
            actual_x, actual_y = actual_point.get("x", 0), actual_point.get(
                "y", 0
            )
            distance_error = math.sqrt(
                (pred_x - actual_x) ** 2 + (pred_y - actual_y) ** 2
            )
            total_distance_error += distance_error

        average_error = total_distance_error / len(predicted)
        max_possible_error = 200
        accuracy = max(0.0, 1.0 - (average_error / max_possible_error))
        return accuracy

    def _create_trajectory_pattern_key(
        self, initial_points: List[Dict]
    ) -> str:
        """Создает ключ для паттерна траектории на основе начальных точек"""
        if not initial_points:
            return "unknown"

        pattern_data = []
        for point in initial_points[:3]:
            x = round(point.get("x", 0) / 20)
            y = round(point.get("y", 0) / 20)
            pattern_data.append(f"{x}_{y}")

        return "_".join(pattern_data)

    def _update_success_factors(self, action_result: Dict[str, Any]) -> None:
        """Обновляет факторы успеха"""
        success = action_result.get("success", False)
        bricks_remaining = action_result.get("remaining_bricks", [])
        if isinstance(bricks_remaining, list):
            bricks_count = len(bricks_remaining)
        else:
            bricks_count = (
                bricks_remaining if isinstance(bricks_remaining, int) else 0
            )

        factors = {
            "ball_speed": action_result.get("ball_speed", 5),
            "bricks_remaining": bricks_count,
            "paddle_distance": action_result.get("movement_distance", 0),
            "prediction_confidence": action_result.get("confidence", 0.5),
        }

        for factor_name, factor_value in factors.items():
            if factor_name not in self.learning_data["success_factors"]:
                self.learning_data["success_factors"][factor_name] = {
                    "total_cases": 0,
                    "successful_cases": 0,
                    "factor_values": [],
                }

            factor_data = self.learning_data["success_factors"][factor_name]
            factor_data["total_cases"] += 1

            if success:
                factor_data["successful_cases"] += 1

            factor_data["factor_values"].append(factor_value)

            if len(factor_data["factor_values"]) > 200:
                factor_data["factor_values"] = factor_data["factor_values"][
                    -100:
                ]

    def _update_learning_stats(self, success: bool) -> None:
        """Обновляет статистику обучения"""
        stats = self.learning_data["learning_stats"]
        stats["total_learning_iterations"] += 1

        if success:
            stats["successful_adaptations"] += 1
        else:
            stats["failed_adaptations"] += 1

        total_attempts = (
            stats["successful_adaptations"] + stats["failed_adaptations"]
        )
        if total_attempts > 0:
            improvement_rate = stats["successful_adaptations"] / total_attempts
            stats["average_improvement"] = (
                stats["average_improvement"] * 0.9 + improvement_rate * 0.1
            )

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
            factor_names = ["ball_speed", "paddle_distance", "reaction_time"]
            feature_vec = [features.get(n, 0.0) for n in factor_names]
            X = np.array([feature_vec])
            proba = model.predict_proba(X)
            return float(proba[0][1]) if proba.shape[1] > 1 else None
        except Exception as e:
            self.logger.debug(f"[ML] Predict failed: {e}")
            return None

    def get_most_common_cluster_offset(self) -> Optional[float]:
        """Возвращает наиболее успешный offset из кластеризации траекторий.

        Анализирует паттерны траекторий из траекторий:
        группирует по offset-кластерам, выбирает кластер с наибольшей
        частотой успешных попаданий.
        Вызывается КАЖДЫЙ РАУНД для оптимизации позиции платформы.
        """
        patterns = self.learning_data.get("trajectory_patterns", {})
        if not patterns:
            return None

        clusters = self.cluster_trajectories()
        if not clusters:
            return None

        cluster_success = {}
        for c in clusters:
            cid = c["cluster"]
            pat = c["pattern"]
            entry = patterns.get(pat)
            if entry is None:
                continue
            rates = entry.get("success_rates", [])
            freq = entry.get("pattern_frequency", 0)
            if rates and freq > 0:
                avg_rate = sum(1 for r in rates if r) / len(rates)
                cluster_success.setdefault(cid, {"total_rate": 0, "count": 0})
                cluster_success[cid]["total_rate"] += avg_rate * freq
                cluster_success[cid]["count"] += freq

        if not cluster_success:
            return None

        best_cluster = max(
            cluster_success,
            key=lambda cid: cluster_success[cid]["total_rate"]
            / cluster_success[cid]["count"],
        )

        cluster_patterns = [
            c for c in clusters if c["cluster"] == best_cluster
        ]
        if not cluster_patterns:
            return None

        # Берём средний x-offset из первой точки траектории
        offsets = []
        for c in cluster_patterns[:10]:
            try:
                coords = [int(x) for x in c["pattern"].split("_")]
                if len(coords) >= 2:
                    offsets.append(coords[0] * 20)  # дёквантуем /20
            except ValueError:
                continue
        return sum(offsets) / len(offsets) if offsets else None

    def _prepare_training_data(self) -> bool:
        """Накопление реальных признаков для ML-модели из success_factors.

        Формирует списки X (признаки) и y (успех/неудача) из фактов игры.
        Возвращает True если данных достаточно для обучения (>= 10).
        """
        factors = self.learning_data.get("success_factors", {})
        X_list: List[List[float]] = []
        y_list: List[int] = []

        factor_names = ["ball_speed", "paddle_distance", "reaction_time"]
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

    def cluster_trajectories(
        self, n_clusters: int = 5
    ) -> List[Dict[str, Any]]:
        """Кластеризует траектории на основе начальных точек"""
        if not self.learning_data["trajectory_patterns"]:
            return []

        pattern_keys = list(self.learning_data["trajectory_patterns"].keys())
        vectors = []
        for key in pattern_keys:
            try:
                coords = [int(x) for x in key.split("_")]
                while len(coords) < 6:
                    coords.append(0)
                vectors.append(coords[:6])
            except ValueError:
                continue

        if len(vectors) < 2:
            return []

        if len(vectors) < n_clusters:
            n_clusters = len(vectors)

        if not SKLEARN_AVAILABLE:
            self.logger.warning(
                "sklearn недоступен, пропускаем кластеризацию траекторий"
            )
            return []

        try:
            kmeans = KMeans(
                n_clusters=n_clusters, random_state=42, n_init="auto"
            )
            clusters = kmeans.fit_predict(vectors)
        except Exception as e:
            self.logger.warning(f"Ошибка кластеризации: {e}")
            return []

        return [
            {"pattern": pattern_keys[i], "cluster": clusters[i]}
            for i in range(len(clusters))
        ]

    def _calculate_cluster_diversity(
        self, trajectory_clusters: List[Dict]
    ) -> float:
        """Рассчитывает разнообразие кластеров траекторий"""
        if not trajectory_clusters:
            return 0.0

        cluster_counts: Dict[int, int] = {}
        for item in trajectory_clusters:
            cluster = item["cluster"]
            cluster_counts[cluster] = cluster_counts.get(cluster, 0) + 1

        total_patterns = len(trajectory_clusters)
        entropy = 0.0

        for count in cluster_counts.values():
            probability = count / total_patterns
            if probability > 0:
                entropy -= probability * math.log2(probability)

        max_entropy = math.log2(len(cluster_counts)) if cluster_counts else 1.0
        diversity = entropy / max_entropy if max_entropy > 0 else 0.0

        return diversity

    def generate_behavior_prompt(
        self, current_situation: Dict[str, Any]
    ) -> str:
        """Генерирует промпт для описания правил поведения и стратегий ИИ"""
        weights = self.learning_data["strategy_weights"]
        prompt = f"""
        Опиши правила поведения и стратегии ИИ в игре на основе следующих параметров:
        - Веса стратегий: aggressive={weights['aggressive']}, conservative={weights['conservative']}, precision={weights['precision']}, speed={weights['speed']}
        - Текущая ситуация: количество кирпичей={current_situation.get('bricks_remaining', 25)}, скорость мяча={current_situation.get('ball_speed', 5)}, давление времени={current_situation.get('time_pressure', False)}
        - История успешных/неуспешных действий: {self.learning_data['learning_stats']}
        - Предпочтительные позиции: {self.learning_data['position_preferences']}
        - Паттерны траекторий: {self.learning_data['trajectory_patterns']}

        Сформулируй рекомендации по поведению для текущей ситуации и объясни логику выбора стратегии.
        """
        return prompt

    def set_user_prompt_destruction_control(self, prompt: str) -> None:
        """Устанавливает пользовательский промпт "разрушение и контроль" """
        if not prompt or not prompt.strip():
            prompt = """
        ВАЖНО:
        Приоритет: точность попадания в оставшиеся блоки. Если осталось менее 10 блоков, использовать точное прицеливание. 
                   Скорость платформы должна быть достаточной для достижения цели, но не избыточной.
        
        Поведение: всегда позиционировать платформу так что бы отбитие мяча было точно в оставшийся блок. 
                   траектория мяча известна. секция платформы с определенным углом отбития известна. 
                   координаты оставшихся блоков известны. нужно только правильно позиционировать платформу.

        ИСКЛЮЧИТЬ: многократное отбитие мяча в потолок, если на пути мяча нет блоков.
        КРИТИЧНО: не допускать более 2 последовательных отбитий в пустоту. после 2 отбитий в пустоту 
                  принудительно использовать координаты оставшихся блоков для точного прицеливания.
                  использовать лог передвижения платформы для анализа и улучшения позиционирования.
        """

        self.learning_data["user_prompt_destruction_control"] = prompt
        self.save_model()

    def get_user_prompt_destruction_control(self) -> str:
        """Возвращает текущий пользовательский промпт "разрушение и контроль"."""
        prompt = self.learning_data.get("user_prompt_destruction_control", "")
        return str(prompt) if prompt else ""

    def apply_user_prompt_rules(
        self, current_situation: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Применяет правила из пользовательского промпта к текущей ситуации."""
        prompt = self.get_user_prompt_destruction_control()
        if not prompt:
            return {}

        applied_rules: Dict[str, Any] = {}
        prompt_lower = prompt.lower()

        if (
            "осталось" in prompt_lower
            or "осталось менее" in prompt_lower
            or "мало блоков" in prompt_lower
        ):
            bricks_remaining = current_situation.get("bricks_remaining", 25)
            if bricks_remaining <= 10:
                applied_rules["precision_priority"] = True
                applied_rules["aggressive_penalty"] = float(0.7)

        if (
            "скорость платформы" in prompt_lower
            or "не избыточной" in prompt_lower
        ):
            applied_rules["speed_limit"] = float(2.5)

        if (
            "точное прицеливание" in prompt_lower
            or "точность попадания" in prompt_lower
        ):
            applied_rules["precision_boost"] = float(1.3)

        if (
            "разрушение" in prompt_lower
            or "все блоки" in prompt_lower
            or "50 блоков" in prompt_lower
        ):
            applied_rules["destruction_priority"] = True
            applied_rules["completion_goal"] = int(50)

        if "координаты" in prompt_lower or "координат" in prompt_lower:
            applied_rules["use_brick_coordinates"] = True
            applied_rules["force_precise_targeting"] = True

        if (
            "отбитие" in prompt_lower and "пустот" in prompt_lower
        ) or "более 2" in prompt_lower:
            applied_rules["max_empty_bounces"] = int(2)
            applied_rules["prevent_empty_bounces"] = True

        if "лог" in prompt_lower and "передвижен" in prompt_lower:
            applied_rules["use_movement_log"] = True

        return applied_rules

    def get_strategy_recommendation(
        self, current_situation: Dict[str, Any]
    ) -> Dict[str, float]:
        """Возвращает рекомендации по стратегии для текущей ситуации"""
        base_weights = self.learning_data["strategy_weights"].copy()

        bricks_count = current_situation.get("bricks_remaining", 25)
        ball_speed = current_situation.get("ball_speed", 5)
        time_pressure = current_situation.get("time_pressure", False)

        if bricks_count <= 5:
            base_weights["precision"] *= 1.3
            base_weights["aggressive"] *= 0.8
        elif bricks_count >= 20:
            base_weights["aggressive"] *= 1.2
            base_weights["precision"] *= 0.9

        if ball_speed >= 80:
            base_weights["speed"] *= 1.3
            base_weights["conservative"] *= 0.8

        total_weight = sum(base_weights.values())
        if total_weight > 0:
            normalized_weights: Dict[str, float] = {
                k: float(v / total_weight) for k, v in base_weights.items()
            }
            return normalized_weights

        return {k: float(v) for k, v in base_weights.items()}

    def get_optimal_position_preference(self, paddle_x: int) -> float:
        """Возвращает предпочтительность позиции на основе исторических данных"""
        position_segment = int(paddle_x / 80)

        if position_segment in self.learning_data["position_preferences"]:
            success_rate = self.learning_data["position_preferences"][
                position_segment
            ].get("success_rate", 0.5)
            return float(success_rate)

        return float(0.5)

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

    def get_adaptive_paddle_speed(
        self, ball_speed: int, distance_to_target: float
    ) -> float:
        """Возвращает адаптивную скорость платформы на основе скорости мяча и расстояния до цели"""
        speed_category = (ball_speed // 5) * 5

        if speed_category not in self.learning_data["paddle_speed_factors"]:
            self.learning_data["paddle_speed_factors"][speed_category] = {
                "speed_multipliers": [],
                "success_cases": 0,
                "total_cases": 0,
            }

        factors = self.learning_data["paddle_speed_factors"][speed_category]

        if factors["speed_multipliers"]:
            avg_multiplier = sum(factors["speed_multipliers"]) / len(
                factors["speed_multipliers"]
            )
            distance_factor = min(10.0, distance_to_target / 100.0)
            result = max(0.5, min(10.0, avg_multiplier * distance_factor))
            return float(result)

        base_multiplier = max(1.0, ball_speed / 10.0)
        distance_factor = min(10.0, distance_to_target / 100.0)
        return max(0.5, min(10.0, base_multiplier * distance_factor))

    def update_paddle_speed_feedback(
        self, ball_speed: int, speed_multiplier: float, success: bool
    ) -> None:
        """Обновляет данные о скорости платформы на основе результата"""
        if ball_speed < 0:
            raise ValueError("ball_speed не может быть отрицательным")

        if speed_multiplier <= 0:
            raise ValueError("speed_multiplier должен быть положительным")

        speed_category = (ball_speed // 5) * 5

        if speed_category not in self.learning_data["paddle_speed_factors"]:
            self.learning_data["paddle_speed_factors"][speed_category] = {
                "speed_multipliers": [],
                "success_cases": 0,
                "total_cases": 0,
            }

        factors = self.learning_data["paddle_speed_factors"][speed_category]
        factors["total_cases"] += 1

        if success:
            factors["success_cases"] += 1
            factors["speed_multipliers"].append(speed_multiplier)

        if len(factors["speed_multipliers"]) > 50:
            factors["speed_multipliers"] = factors["speed_multipliers"][-25:]

    _model_lock: threading.RLock = threading.RLock()
    _last_save_time: float = 0.0
    SAVE_INTERVAL: float = 3.0  # Не чаще раза в 3 секунды

    def save_model(self) -> None:
        """Сохраняет модель в файл (не чаще SAVE_INTERVAL секунд)."""
        if not self._model_ready.is_set():
            return
        import time as _time

        now = _time.time()
        if now - self._last_save_time < self.SAVE_INTERVAL:
            return  # Троттлинг — не сохраняем слишком часто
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

    def get_learning_progress(self) -> Dict[str, Any]:
        """Возвращает прогресс обучения"""
        stats = self.learning_data["learning_stats"]

        if stats["total_learning_iterations"] == 0:
            return {"message": "Обучение еще не начато"}

        success_rate = (
            stats["successful_adaptations"]
            / stats["total_learning_iterations"]
        )

        trajectory_clusters = self.cluster_trajectories()
        unique_clusters = (
            len(set(cluster["cluster"] for cluster in trajectory_clusters))
            if trajectory_clusters
            else 0
        )
        cluster_diversity = self._calculate_cluster_diversity(
            trajectory_clusters
        )

        model_metrics = self.learning_data.get("model_metrics", {})
        model_accuracy = model_metrics.get("last_accuracy", None)
        model_trained = (
            self.learning_data.get("success_prediction_model") is not None
        )

        result = {
            "total_iterations": stats["total_learning_iterations"],
            "success_rate": success_rate,
            "average_improvement": stats["average_improvement"],
            "strategy_weights": self.learning_data["strategy_weights"],
            "learned_positions": len(
                self.learning_data["position_preferences"]
            ),
            "trajectory_patterns": len(
                self.learning_data["trajectory_patterns"]
            ),
            "trajectory_clusters_count": unique_clusters,
            "cluster_diversity": cluster_diversity,
            "prediction_model_trained": model_trained,
        }

        if model_accuracy is not None:
            result["prediction_model_accuracy"] = model_accuracy
            result["model_training_samples"] = model_metrics.get(
                "training_samples", 0
            )
            result["model_test_samples"] = model_metrics.get("test_samples", 0)
            result["model_features_count"] = model_metrics.get(
                "features_count", 0
            )

        return result
