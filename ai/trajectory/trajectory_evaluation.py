"""
Модуль оценки эффективности траектории для TrajectoryPredictor.
Содержит методы для оценки траектории и поиска оптимальной позиции.
"""

import math
from typing import Dict, List, Optional

from ..game_state import Point
from .ball_simulation import (
    PADDLE_ANGLE_LEFT_CENTER,
    PADDLE_ANGLE_LEFT_EDGE,
    PADDLE_ANGLE_RIGHT_CENTER,
    PADDLE_ANGLE_SPAN,
    PADDLE_CENTER_GAP,
    PADDLE_OFFSET_MAX,
)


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
                brick_top = getattr(
                    brick, "top", brick.y if hasattr(brick, "y") else 0
                )
                brick_bottom = getattr(
                    brick, "bottom", brick_top + getattr(brick, "height", 20)
                )

                if (
                    brick_left - ball_radius
                    <= point.x
                    <= brick_right + ball_radius
                    and brick_top - ball_radius
                    <= point.y
                    <= brick_bottom + ball_radius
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
        self,
        landing_x: float,
        paddle_cx: float,
        paddle_width: int,
        ball_speed: int,
        bricks_count: int = 0,
        vel_x: float = 0.0,
    ) -> float:
        offset_raw = (landing_x - paddle_cx) / (paddle_width / 2)
        offset_raw = max(-PADDLE_OFFSET_MAX, min(PADDLE_OFFSET_MAX, offset_raw))
        abs_offset = abs(offset_raw)

        if offset_raw >= PADDLE_CENTER_GAP:
            angle_deg = (
                PADDLE_ANGLE_RIGHT_CENTER
                - (abs_offset / PADDLE_OFFSET_MAX) * PADDLE_ANGLE_SPAN
            )
        elif offset_raw <= -PADDLE_CENTER_GAP:
            angle_deg = (
                PADDLE_ANGLE_LEFT_CENTER
                + (abs_offset / PADDLE_OFFSET_MAX) * (PADDLE_ANGLE_LEFT_EDGE - PADDLE_ANGLE_LEFT_CENTER)
            )
        else:
            angle_deg = (
                PADDLE_ANGLE_RIGHT_CENTER
                if vel_x >= 0
                else PADDLE_ANGLE_LEFT_CENTER
            )

        angle_rad = math.radians(angle_deg)
        best_vx, best_vy = 0, -1
        best_error = float("inf")
        best_vx_horiz, best_vy_horiz = 0, -1
        best_horiz_error = float("inf")
        max_m = max(1, ball_speed)
        for cvx in range(-max_m, max_m + 1):
            for cvy in range(-max_m, 0):
                if cvx == 0 and cvy == 0:
                    continue
                err = abs(angle_rad - math.atan2(-cvy, cvx))
                if err < best_error:
                    best_error = err
                    best_vx, best_vy = cvx, cvy
                if cvx != 0 and err < best_horiz_error:
                    best_horiz_error = err
                    best_vx_horiz, best_vy_horiz = cvx, cvy
        if best_error > 0.087 and ball_speed < 10:
            for scale in range(2, 11):
                max_s = max(1, ball_speed * scale)
                for cvx in range(-max_s, max_s + 1):
                    for cvy in range(-max_s, 0):
                        if cvx == 0 and cvy == 0:
                            continue
                        err = abs(angle_rad - math.atan2(-cvy, cvx))
                        if err < best_error:
                            best_error = err
                            best_vx, best_vy = cvx, cvy
                        if cvx != 0 and err < best_horiz_error:
                            best_horiz_error = err
                            best_vx_horiz, best_vy_horiz = cvx, cvy
                if best_error <= 0.087:
                    break
        if best_vx == 0 and best_horiz_error < float("inf"):
            ratio = best_horiz_error / best_error if best_error > 0 else 2.0
            if ratio < 3.0:
                best_vx, best_vy = best_vx_horiz, best_vy_horiz
        return math.atan2(best_vy, best_vx)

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
        # Используем ВСЕ блоки из матрицы координат.
        # Векторы считаются от точки падения до центра каждого блока.
        # Выбирается paddle_cx, дающая наименьшее расхождение между
        # углом отскока и углом вектора landing→brick.
        coords = getattr(game_state, "brick_coordinates", None)

        best_position = intersection_point.x
        best_score = -1.0
        cluster_offset = None
        ml_probas: Dict[float, float] = {}

        if learning_system is not None:
            try:
                cluster_offset = (
                    learning_system.get_most_common_cluster_offset()
                )
            except Exception:
                pass

        if not coords:
            if not game_state.remaining_bricks:
                return intersection_point.x
            # Fallback: перебор 11 кандидатов через симуляцию
            return self._fallback_brute_force(
                intersection_point,
                game_state,
                trajectory_predictor,
                learning_system,
                cluster_offset,
                ml_probas,
            )

        ball_speed = getattr(game_state, "ball_speed", 5)
        paddle_width = getattr(game_state, "paddle_width", 120)

        # Все блоки выше точки падения — целевые (вектор вверх)
        target_bricks = [
            (cx, cy) for (cx, cy) in coords if cy < intersection_point.y
        ]
        if not target_bricks:
            target_bricks = list(coords)

        # ВЕКТОРНЫЙ ПОДХОД: для каждого блока — угол, минимальное расхождение
        for brick_cx, brick_cy in target_bricks:
            dx = brick_cx - intersection_point.x
            dy = brick_cy - paddle_top_y
            target_angle = math.atan2(dy, dx) if dy != 0 else 0.0

            best_for_brick = intersection_point.x
            best_delta = float("inf")

            for offset in range(-50, 51, 10):
                test_x = intersection_point.x + offset
                test_x = max(
                    self._paddle_half,
                    min(self.screen_width - self._paddle_half, test_x),
                )
                bricks_count = len(coords) if coords else 0
                bounce_angle = self._bounce_angle_for_position(
                    intersection_point.x,
                    test_x,
                    paddle_width,
                    ball_speed,
                    bricks_count=bricks_count,
                    vel_x=ball_vel_x,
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
                    "paddle_distance": abs(
                        best_for_brick - intersection_point.x
                    ),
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

        import logging as _eval_logging
        _eval_logging.getLogger("trajectory_sim").warning(
            f"[EVALUATOR RESULT] best_position={best_position:.0f} "
            f"best_score={best_score:.3f} "
            f"intersection_x={intersection_point.x:.0f}"
        )
        return best_position

    def _fallback_brute_force(
        self,
        intersection_point,
        game_state,
        trajectory_predictor,
        learning_system,
        cluster_offset,
        ml_probas,
    ) -> float:
        """Fallback: перебор 11 кандидатов с полной симуляцией траектории."""
        best_position = intersection_point.x
        best_score = -1.0

        bricks_to_target = list(game_state.remaining_bricks)

        for offset in range(-50, 51, 10):
            test_x = intersection_point.x + offset
            test_x = max(
                self._paddle_half,
                min(self.screen_width - self._paddle_half, test_x),
            )

            after_bounce_trajectory = (
                trajectory_predictor.predict_after_bounce_trajectory(
                    game_state,
                    intersection_point,
                    intersection_point.x,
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
