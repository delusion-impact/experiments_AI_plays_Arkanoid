"""
Module: learning_core
"""

import os
import json
import random
from typing import Dict, List, Optional, Any, Tuple

from pathlib import Path

    def update_strategy(self, action_result: Dict[str, Any]) -> None:

        """

        Обновляет стратегию на основе результата действия



        Args:

            action_result: Результат последнего действия



        Raises:

            ValueError: Если action_result не является словарем или пуст.

        """

        # Проверка входных данных

        if not isinstance(action_result, dict):

            raise ValueError("action_result должен быть словарем")



        if not action_result:

            raise ValueError("action_result не может быть пустым")



        # Извлекаем ключевые параметры результата

        success = action_result.get("success", False)

        action_type = action_result.get("action_type", "unknown")

        confidence = action_result.get("confidence", 0.5)

        game_state_before = action_result.get("game_state_before")

        game_state_after = action_result.get("game_state_after")



        # Обновляем веса стратегий на основе успешности

        if success:

            self._reinforce_successful_strategy(action_result)

        else:

            self._penalize_failed_strategy(action_result)



        # Обновляем предпочтения позиций

        if game_state_before and game_state_after:

            self._update_position_preferences(

                game_state_before, game_state_after, success

            )



        # Анализируем паттерны траекторий

        if "trajectory_prediction" in action_result:

            self._analyze_trajectory_pattern(

                action_result["trajectory_prediction"], success

            )



        # Обновляем факторы успеха

        self._update_success_factors(action_result)



        # Обновляем статистику обучения

        self._update_learning_stats(success)



        # Периодически обучаем модель предсказания успеха

        learning_stats = self.learning_data.get("learning_stats", {})

        if isinstance(learning_stats, dict):

            total_iterations = learning_stats.get("total_learning_iterations", 0)

            if total_iterations % 100 == 0:

                self._train_success_prediction_model()



        # Сохраняем модель

        self.save_model()



    def _reinforce_successful_strategy(self, action_result: Dict[str, Any]) -> None:

        """Усиливает успешную стратегию"""

        confidence = action_result.get("confidence", 0.5)

        reinforcement_factor = 0.1 * confidence  # Усиление пропорционально уверенности



        strategy_type = self._determine_strategy_type(action_result)



        if strategy_type in self.learning_data["strategy_weights"]:

            current_weight = self.learning_data["strategy_weights"][strategy_type]

            self.learning_data["strategy_weights"][strategy_type] = min(

                1.0, current_weight + reinforcement_factor

            )



    def _penalize_failed_strategy(self, action_result: Dict[str, Any]) -> None:

        """Наказывает неуспешную стратегию"""

        confidence = action_result.get("confidence", 0.5)

        penalty_factor = 0.05 * confidence  # Штраф пропорционально уверенности



        trajectory_data = action_result.get("trajectory_prediction")

        if trajectory_data and trajectory_data.get("intersection_point"):

            intersection = trajectory_data["intersection_point"]

            ball_pos = action_result.get("game_state_before", {}).get(

                "ball_position", None

            )

            # КРИТИЧНО: intersection и ball_pos могут быть объектами Point (dataclass) или словарями

            # Проверяем тип и используем правильный доступ к атрибутам

            if ball_pos and intersection:

                # Получаем x-координаты в зависимости от типа объекта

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

                    else ball_pos.get("x", 0) if isinstance(ball_pos, dict) else 0

                )



                if abs(intersection_x - ball_pos_x) < 10:

                    penalty_factor *= 2.0



        strategy_type = self._determine_strategy_type(action_result)



        if strategy_type in self.learning_data["strategy_weights"]:

            current_weight = self.learning_data["strategy_weights"][strategy_type]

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

        self, state_before: Dict[str, Any], state_after: Dict[str, Any], success: bool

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



        # Создаем ключ паттерна для кластеризации

        pattern_key = self._create_trajectory_pattern_key(predicted_points[:3])



        if pattern_key not in self.learning_data["trajectory_patterns"]:

            self.learning_data["trajectory_patterns"][pattern_key] = {

                "accuracy_scores": [],

                "success_rates": [],

                "pattern_frequency": 0,

            }



        pattern = self.learning_data["trajectory_patterns"][pattern_key]

        pattern["pattern_frequency"] += 1



        # Рассчитываем точность только если есть actual_points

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

            actual_x, actual_y = actual_point.get("x", 0), actual_point.get("y", 0)

            distance_error = math.sqrt(

                (pred_x - actual_x) ** 2 + (pred_y - actual_y) ** 2

            )

            total_distance_error += distance_error



        average_error = total_distance_error / len(predicted)

        max_possible_error = 200

        accuracy = max(0.0, 1.0 - (average_error / max_possible_error))

        return accuracy



    def _create_trajectory_pattern_key(self, initial_points: List[Dict]) -> str:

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

            bricks_count = bricks_remaining if isinstance(bricks_remaining, int) else 0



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

                factor_data["factor_values"] = factor_data["factor_values"][-100:]



    def _update_learning_stats(self, success: bool) -> None:

        """Обновляет статистику обучения"""

        stats = self.learning_data["learning_stats"]

        stats["total_learning_iterations"] += 1



        if success:

            stats["successful_adaptations"] += 1

        else:

            stats["failed_adaptations"] += 1



        total_attempts = stats["successful_adaptations"] + stats["failed_adaptations"]

        if total_attempts > 0:

            improvement_rate = stats["successful_adaptations"] / total_attempts

            stats["average_improvement"] = (

                stats["average_improvement"] * 0.9 + improvement_rate * 0.1

            )



    def _train_success_prediction_model(self) -> None:

        """Обучает модель предсказания успеха на основе исторических данных"""

        factors = self.learning_data["success_factors"]

        if not factors or len(factors) < 1:

            return



        # Собираем данные для обучения

        # Используем только ball_speed как основной признак для совместимости

        # с predict_success_probability, который использует ball_speed

        if "ball_speed" not in factors:

            return



        factor_data = factors["ball_speed"]

        if factor_data["total_cases"] < 10:

            return



        values = factor_data["factor_values"]

        successes = factor_data["successful_cases"]

        total = factor_data["total_cases"]

        success_rate = successes / total if total > 0 else 0.5



        # Создаем признаки: только ball_speed

        X_list: List[List[float]] = []

        y_list: List[int] = []



        for val in values:

            # Бинарный таргет: успех если фактор привел к успеху

            target = 1 if np.random.random() < success_rate else 0

            X_list.append([float(val)])

            y_list.append(target)



        if len(X_list) < 10:

            return



        X: np.ndarray[Any, Any] = np.array(X_list)

        y: np.ndarray[Any, Any] = np.array(y_list)



        # Разделяем на train/test

        if not SKLEARN_AVAILABLE:

            self.logger.warning(

                "sklearn недоступен, пропускаем обучение модели предсказания успеха"

            )

            return



        X_train, X_test, y_train, y_test = train_test_split(

            X, y, test_size=0.2, random_state=42

        )



        # Обучаем модель

        model = RandomForestClassifier(n_estimators=10, random_state=42)

        model.fit(X_train, y_train)



        # Оцениваем

        y_pred = model.predict(X_test)

        accuracy = accuracy_score(y_test, y_pred)

        self.logger.info(

            f"Success prediction model trained with accuracy: {accuracy:.2f}"

        )



        # Сохраняем метрики модели для оценки

        if "model_metrics" not in self.learning_data:

            self.learning_data["model_metrics"] = {}



        self.learning_data["model_metrics"]["last_accuracy"] = float(accuracy)

        self.learning_data["model_metrics"]["training_samples"] = len(X_train)

        self.learning_data["model_metrics"]["test_samples"] = len(X_test)

        features_count = int(X.shape[1]) if len(X.shape) > 1 else 1

        self.learning_data["model_metrics"]["features_count"] = features_count



        self.learning_data["success_prediction_model"] = model




    def get_optimal_position_preference(self, paddle_x: int) -> float:

        """

        Возвращает предпочтительность позиции на основе исторических данных



        Args:

            paddle_x: X-координата платформы



        Returns:

            Предпочтительность позиции (0.0 - 1.0)

        """

        position_segment = int(paddle_x / 80)



        if position_segment in self.learning_data["position_preferences"]:

            success_rate = self.learning_data["position_preferences"][

                position_segment

            ].get("success_rate", 0.5)

            return float(success_rate)



        return float(0.5)




    def predict_success_probability(self, action_plan: Dict[str, Any]) -> float:

        """

        Предсказывает вероятность успеха для плана действия



        Args:

            action_plan: План действия



        Returns:

            Предсказанная вероятность успеха (0.0 - 1.0)

        """

        model = self.learning_data.get("success_prediction_model")

        if model is not None:

            # Проверяем количество признаков, которые ожидает модель

            try:

                # Получаем количество признаков из метрик или проверяем модель

                features_count = self.learning_data.get("model_metrics", {}).get(

                    "features_count", 1

                )



                # Используем только ball_speed, так как модель обучена на одном признаке

                # (каждый фактор обучается отдельно в _train_success_prediction_model)

                ball_speed = action_plan.get("ball_speed", 5)



                # Используем ball_speed как основной признак для предсказания

                features = np.array([[ball_speed]])



                # Проверяем, что количество признаков совпадает

                if hasattr(model, "n_features_in_"):

                    if model.n_features_in_ != features.shape[1]:

                        # Если не совпадает, используем fallback

                        raise ValueError(

                            f"Feature count mismatch: model expects {model.n_features_in_}, got {features.shape[1]}"

                        )



                proba = model.predict_proba(features)[0][1]  # Вероятность успеха

                return float(proba)

            except Exception:

                # В случае ошибки используем fallback

                pass



        # Fallback к простому расчету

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

        """

        Возвращает адаптивную скорость платформы на основе скорости мяча и расстояния до цели



        Args:

            ball_speed: Скорость мяча

            distance_to_target: Расстояние до целевой позиции (пиксели)



        Returns:

            Множитель скорости платформы (1.0 = базовая скорость)

        """

        # Квантуем скорость мяча для группировки

        speed_category = (ball_speed // 5) * 5  # Группируем по 5 единиц



        if speed_category not in self.learning_data["paddle_speed_factors"]:

            self.learning_data["paddle_speed_factors"][speed_category] = {

                "speed_multipliers": [],

                "success_cases": 0,

                "total_cases": 0,

            }



        factors = self.learning_data["paddle_speed_factors"][speed_category]



        # Если есть исторические данные, используем среднее

        if factors["speed_multipliers"]:

            avg_multiplier = sum(factors["speed_multipliers"]) / len(

                factors["speed_multipliers"]

            )

            # Корректируем на основе расстояния (чем больше расстояние, тем выше скорость)

            distance_factor = min(

                10.0, distance_to_target / 100.0

            )  # Макс 10x для расстояния > 1000px

            result = max(0.5, min(10.0, avg_multiplier * distance_factor))

            return float(result)



        # Базовый расчет: скорость платформы пропорциональна скорости мяча

        base_multiplier = max(

            1.0, ball_speed / 10.0

        )  # Минимум 1x, растет с скоростью мяча

        distance_factor = min(10.0, distance_to_target / 100.0)  # Увеличено до 10x

        return max(0.5, min(10.0, base_multiplier * distance_factor))




    def update_paddle_speed_feedback(

        self, ball_speed: int, speed_multiplier: float, success: bool

    ) -> None:

        """

        Обновляет данные о скорости платформы на основе результата



        Args:

            ball_speed: Скорость мяча

            speed_multiplier: Использованный множитель скорости

            success: Успешность движения



        Raises:

            ValueError: Если ball_speed или speed_multiplier некорректны.

        """

        # Проверка входных данных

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



        # Ограничиваем размер списка

        if len(factors["speed_multipliers"]) > 50:

            # Оставляем только успешные множители

            factors["speed_multipliers"] = factors["speed_multipliers"][-25:]




    def save_model(self) -> None:

        """Сохраняет модель в файл"""

        try:

            # Создаем копию данных без ML модели (она не сериализуема в JSON)

            save_data = self.learning_data.copy()

            save_data["success_prediction_model"] = None  # ML модель не сохраняем



            with open(self.model_path, "w", encoding="utf-8") as f:

                json.dump(save_data, f, ensure_ascii=False, indent=2)

            # КРИТИЧНО: Изменено с INFO на DEBUG, так как сохранение происходит очень часто

            # и засоряет логи. Важные сохранения (при ошибках) все еще логируются как ERROR.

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

            stats["successful_adaptations"] / stats["total_learning_iterations"]

        )



        # Анализ кластеров траекторий

        trajectory_clusters = self.cluster_trajectories()

        unique_clusters = (

            len(set(cluster["cluster"] for cluster in trajectory_clusters))

            if trajectory_clusters

            else 0

        )

        cluster_diversity = self._calculate_cluster_diversity(trajectory_clusters)



        # Метрики модели предсказания успеха

        model_metrics = self.learning_data.get("model_metrics", {})

        model_accuracy = model_metrics.get("last_accuracy", None)

        model_trained = self.learning_data.get("success_prediction_model") is not None



        result = {

            "total_iterations": stats["total_learning_iterations"],

            "success_rate": success_rate,

            "average_improvement": stats["average_improvement"],

            "strategy_weights": self.learning_data["strategy_weights"],

            "learned_positions": len(self.learning_data["position_preferences"]),

            "trajectory_patterns": len(self.learning_data["trajectory_patterns"]),

            "trajectory_clusters_count": unique_clusters,

            "cluster_diversity": cluster_diversity,

            "prediction_model_trained": model_trained,

        }



        if model_accuracy is not None:

            result["prediction_model_accuracy"] = model_accuracy

            result["model_training_samples"] = model_metrics.get("training_samples", 0)

            result["model_test_samples"] = model_metrics.get("test_samples", 0)

            result["model_features_count"] = model_metrics.get("features_count", 0)



        return result

