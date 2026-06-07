"""
Mixin for paddle position and speed adaptation.
"""

from typing import Any, Dict


class LearningSystemPaddleMixin:
    """Mixin with paddle position and speed methods."""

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

    def get_optimal_position_preference(self, paddle_x: int) -> float:
        """Возвращает предпочтительность позиции на основе исторических данных"""
        position_segment = int(paddle_x / 80)

        if position_segment in self.learning_data["position_preferences"]:
            success_rate = self.learning_data["position_preferences"][
                position_segment
            ].get("success_rate", 0.5)
            return float(success_rate)

        return float(0.5)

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
