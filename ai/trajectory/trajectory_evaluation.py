"""
Модуль оценки эффективности траектории для TrajectoryPredictor.
Содержит методы для оценки траектории и поиска оптимальной позиции.
"""

import math
from typing import List, Optional

from ai.game_state import Point


class TrajectoryEvaluator:
    """Класс для оценки эффективности траектории"""

    def __init__(self, screen_width: int = 800, paddle_half: int = 60):
        self.screen_width = screen_width
        self.ball_radius = 8
        self._paddle_half = paddle_half

    def evaluate_trajectory_effectiveness(
        self, trajectory: List[Point], bricks: List
    ) -> float:
        """
        Оценивает эффективность траектории по количеству кубиков,
        в которые попадет мяч.
        """
        hit_count = 0
        hit_bricks = set()
        ball_radius = self.ball_radius

        for point in trajectory:
            if not hasattr(point, "x") or not hasattr(point, "y"):
                continue

            for brick in bricks:
                brick_id = id(brick)
                if brick_id in hit_bricks:
                    continue

                brick_left = getattr(
                    brick, "left", brick.x if hasattr(brick, "x") else 0
                )
                brick_right = getattr(
                    brick, "right", brick_left + getattr(brick, "width", 60)
                )
                brick_top = getattr(brick, "top", brick.y if hasattr(brick, "y") else 0)
                brick_bottom = getattr(
                    brick, "bottom", brick_top + getattr(brick, "height", 20)
                )

                if (
                    brick_left - ball_radius <= point.x <= brick_right + ball_radius
                    and brick_top - ball_radius <= point.y <= brick_bottom + ball_radius
                ):
                    center_in_brick = (
                        brick_left <= point.x <= brick_right
                        and brick_top <= point.y <= brick_bottom
                    )

                    closest_x = max(brick_left, min(point.x, brick_right))
                    closest_y = max(brick_top, min(point.y, brick_bottom))
                    distance = math.sqrt(
                        (point.x - closest_x) ** 2 + (point.y - closest_y) ** 2
                    )

                    if center_in_brick or distance <= ball_radius:
                        hit_count += 1
                        hit_bricks.add(brick_id)
                        break

        return hit_count

    def find_optimal_bounce_position(
        self,
        intersection_point: Point,
        game_state,
        trajectory_predictor,
        learning_system=None,
        ball_vel_x: float = 0,
        paddle_top_y: float = 0,
    ) -> Optional[float]:
        """Находит оптимальную позицию на платформе для отскока.

        Args:
            intersection_point: Точка пересечения с платформой (red dot)
            game_state: Текущее состояние игры
            trajectory_predictor: Предсказатель траекторий
            learning_system: LearningSystem для KMeans-кластеризации и ML
            ball_vel_x: Направление мяча по X (для фильтрации блоков)
            paddle_top_y: Y-уровень платформы (для расчёта векторов)
        """
        if not game_state.remaining_bricks:
            return intersection_point.x

        # Фильтрация блоков: ТОЛЬКО в направлении отскока
        bricks_to_target = list(game_state.remaining_bricks)
        if ball_vel_x != 0 and paddle_top_y > 0:
            direction = 1 if ball_vel_x < 0 else -1
            bricks_to_target = [
                b for b in bricks_to_target
                if (b.centerx - intersection_point.x) * direction > 0
            ]
        if not bricks_to_target:
            bricks_to_target = list(game_state.remaining_bricks)

        best_position = intersection_point.x
        best_score = -1.0

        # Bias из KMeans-кластеризации (какой offset исторически успешен)
        cluster_offset = None
        ml_probas: Dict[float, float] = {}
        if learning_system is not None:
            try:
                cluster_offset = learning_system.get_most_common_cluster_offset()
            except Exception:
                pass

        for offset in range(-50, 51, 10):
            test_x = intersection_point.x + offset
            test_x = max(
                self._paddle_half, min(self.screen_width - self._paddle_half, test_x)
            )

            after_bounce_trajectory = (
                trajectory_predictor.predict_after_bounce_trajectory(
                    game_state, intersection_point, intersection_point.x,
                    paddle_center_x=test_x,
                )
            )

            score = self.evaluate_trajectory_effectiveness(
                after_bounce_trajectory, bricks_to_target
            )

            # ML-предсказание вероятности успеха для этой позиции
            if learning_system is not None:
                features = {
                    "ball_speed": getattr(game_state, "ball_speed", 5),
                    "paddle_distance": abs(test_x - intersection_point.x),
                    "reaction_time": 0.5,
                }
                ml_prob = learning_system.predict_success_probability(features)
                if ml_prob is not None:
                    ml_probas[test_x] = ml_prob
                    score += ml_prob * 2  # ML bias

            # KMeans cluster bias: предпочтение исторически успешным offset
            if cluster_offset is not None and cluster_offset != 0:
                distance_to_cluster = abs(test_x - cluster_offset)
                cluster_bonus = max(0, 1.0 - distance_to_cluster / 100)
                score += cluster_bonus

            if score > best_score:
                best_score = score
                best_position = test_x

        return best_position


class AdaptiveTrajectoryGetter:
    """Класс для получения адаптивной траектории"""

    @staticmethod
    def get_optimized_trajectory(
        trajectory_predictor, game_state: any, max_relevant_points: int = 40
    ) -> List[Point]:
        """Получает оптимизированную траекторию"""
        full_trajectory = trajectory_predictor.predict_trajectory(game_state)

        if len(full_trajectory) <= max_relevant_points:
            return full_trajectory

        return full_trajectory[:max_relevant_points]

    @staticmethod
    def get_adaptive_trajectory(
        trajectory_predictor, game_state: any, ball_y: float, paddle_y: float
    ) -> List[Point]:
        """Получает адаптивную траекторию в зависимости от расстояния до платформы"""
        distance_to_paddle = paddle_y - ball_y if ball_y < paddle_y else 0

        if distance_to_paddle < 50:
            max_points = 100
        elif distance_to_paddle < 150:
            max_points = 80
        elif distance_to_paddle < 300:
            max_points = 60
        else:
            max_points = 40

        full_trajectory = trajectory_predictor.predict_trajectory(game_state)
        return full_trajectory[:max_points]
