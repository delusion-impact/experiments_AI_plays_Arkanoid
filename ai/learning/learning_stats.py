"""
Mixin for learning statistics tracking and progress reporting.
"""

from typing import Any, Dict


class LearningSystemStatsMixin:
    """Mixin with learning statistics methods."""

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
