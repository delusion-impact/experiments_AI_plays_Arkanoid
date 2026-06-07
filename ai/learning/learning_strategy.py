"""
Mixin for strategy update and recommendation logic.
"""

from typing import Any, Dict


class LearningSystemStrategyMixin:
    """Mixin with strategy update and recommendation methods."""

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
