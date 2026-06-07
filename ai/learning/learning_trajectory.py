"""
Mixin for trajectory pattern analysis and clustering.
"""

import math
from typing import Any, Dict, List, Optional

try:
    from sklearn.cluster import KMeans

    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    KMeans = None


class LearningSystemTrajectoryMixin:
    """Mixin with trajectory analysis and clustering methods."""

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

        offsets = []
        for c in cluster_patterns[:10]:
            try:
                coords = [int(x) for x in c["pattern"].split("_")]
                if len(coords) >= 2:
                    offsets.append(coords[0] * 20)
            except ValueError:
                continue
        return sum(offsets) / len(offsets) if offsets else None
