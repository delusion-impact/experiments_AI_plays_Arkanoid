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

    def _bounce_angle_for_position(
        self, landing_x: float, paddle_cx: float,
        paddle_width: int, ball_speed: int
    ) -> float:
        """Вычисляет угол отскока (от вертикали) для заданной paddle_cx.

        Args:
            landing_x: X точки падения мяча
            paddle_cx: X центра платформы
            paddle_width: Ширина платформы
            ball_speed: Скорость мяча

        Returns:
            float: Угол отскока от вертикали в радианах (положительный = вправо)
        """
        offset_raw = (landing_x - paddle_cx) / (paddle_width / 2)
        offset_raw = max(-0.92, min(0.92, offset_raw))
        zone_half = paddle_width / 6

        if offset_raw < -zone_half:
            vel_x = -int(ball_speed * 0.70)
        elif offset_raw > zone_half:
            vel_x = int(ball_speed * 0.70)
        else:
            direction = 1 if offset_raw >= 0 else -1
            vel_x = direction * int(ball_speed * 0.20)

        if abs(vel_x) < 2:
            vel_x = 2 if offset_raw >= 0 else -2

        vel_y = -ball_speed
        return math.atan2(vel_x, -vel_y)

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

        Использует МАТРИЦУ КООРДИНАТ БЛОКОВ из game_state.brick_coordinates.
        Для каждого блока: вычисляет целевой угол (вектор landing→brick),
        подбирает paddle_cx, минимизирующий расхождение между целевым
        углом и углом отскока. Фильтрует блоки по направлению отскока.

        Если матрица пуста: fallback на перебор 11 кандидатов.
        """
        # Используем brick_coordinates (матрица центров блоков)
        coords = getattr(game_state, "brick_coordinates", None)
        if not coords and not game_state.remaining_bricks:
            return intersection_point.x

        best_position = intersection_point.x
        best_score = -1.0

        # ML-прогноз и KMeans bias
        cluster_offset = None
        ml_probas: Dict[float, float] = {}
        if learning_system is not None:
            try:
                cluster_offset = learning_system.get_most_common_cluster_offset()
            except Exception:
                pass

        ball_speed = getattr(game_state, "ball_speed", 5)
        paddle_width = getattr(game_state, "paddle_width", 120)

        # Определяем, какие блоки достижимы (в направлении отскока)
        if ball_vel_x != 0 and paddle_top_y > 0 and coords:
            direction = 1 if ball_vel_x < 0 else -1
            target_bricks = [
                (cx, cy) for (cx, cy) in coords
                if (cx - intersection_point.x) * direction > 0
                and cy < intersection_point.y
            ]
        else:
            target_bricks = list(coords) if coords else []

        if not target_bricks and coords:
            target_bricks = list(coords)

        if not target_bricks:
            # Fallback: перебор 11 кандидатов через симуляцию
            return self._fallback_brute_force(
                intersection_point, game_state, trajectory_predictor,
                learning_system, cluster_offset, ml_probas,
            )

        # ВЕКТОРНЫЙ ПОДХОД: для каждого блока — угол, минимальное расхождение
        for (brick_cx, brick_cy) in target_bricks:
            dx = brick_cx - intersection_point.x
            dy = brick_cy - paddle_top_y
            target_angle = math.atan2(dx, -dy) if dy != 0 else 0.0

            best_for_brick = intersection_point.x
            best_delta = float("inf")

            for offset in range(-50, 51, 10):
                test_x = intersection_point.x + offset
                test_x = max(
                    self._paddle_half,
                    min(self.screen_width - self._paddle_half, test_x),
                )
                bounce_angle = self._bounce_angle_for_position(
                    intersection_point.x, test_x, paddle_width, ball_speed
                )
                delta = abs(target_angle - bounce_angle)
                if delta < best_delta:
                    best_delta = delta
                    best_for_brick = test_x

            # Оценка: чем меньше delta, тем выше score
            score = 1.0 / (1.0 + best_delta * 5)

            # ML-предсказание вероятности успеха
            if learning_system is not None:
                features = {
                    "ball_speed": ball_speed,
                    "paddle_distance": abs(best_for_brick - intersection_point.x),
                    "reaction_time": 0.5,
                }
                ml_prob = learning_system.predict_success_probability(features)
                if ml_prob is not None:
                    ml_probas[best_for_brick] = ml_prob
                    score += ml_prob * 2

            # KMeans cluster bias
            if cluster_offset is not None and cluster_offset != 0:
                distance_to_cluster = abs(best_for_brick - cluster_offset)
                cluster_bonus = max(0, 1.0 - distance_to_cluster / 100)
                score += cluster_bonus

            if score > best_score:
                best_score = score
                best_position = best_for_brick

        return best_position

    def _fallback_brute_force(
        self, intersection_point, game_state, trajectory_predictor,
        learning_system, cluster_offset, ml_probas,
    ) -> float:
        """Fallback: перебор 11 кандидатов с полной симуляцией траектории."""
        best_position = intersection_point.x
        best_score = -1.0

        bricks_to_target = list(game_state.remaining_bricks)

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

            if learning_system is not None:
                features = {
                    "ball_speed": getattr(game_state, "ball_speed", 5),
                    "paddle_distance": abs(test_x - intersection_point.x),
                    "reaction_time": 0.5,
                }
                ml_prob = learning_system.predict_success_probability(features)
                if ml_prob is not None:
                    ml_probas[test_x] = ml_prob
                    score += ml_prob * 2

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
