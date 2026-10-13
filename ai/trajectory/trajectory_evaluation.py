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
        # Сколько блоков попадёт при последнем рассчитанном прицеле.
        # 0 = прицел не продуктивен (ни одна позиция не бьёт в блок),
        # тогда допустима подмена цели антизацикливанием.
        self.last_aim_hits: int = 0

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
        vel_x: float = 0.0,
    ) -> float:
        offset_raw = (landing_x - paddle_cx) / (paddle_width / 2)
        offset_raw = max(
            -PADDLE_OFFSET_MAX, min(PADDLE_OFFSET_MAX, offset_raw)
        )
        abs_offset = abs(offset_raw)

        if offset_raw >= PADDLE_CENTER_GAP:
            angle_deg = (
                PADDLE_ANGLE_RIGHT_CENTER
                - (abs_offset / PADDLE_OFFSET_MAX) * PADDLE_ANGLE_SPAN
            )
        elif offset_raw <= -PADDLE_CENTER_GAP:
            angle_deg = PADDLE_ANGLE_LEFT_CENTER + (
                abs_offset / PADDLE_OFFSET_MAX
            ) * (PADDLE_ANGLE_LEFT_EDGE - PADDLE_ANGLE_LEFT_CENTER)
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

        Всегда использует полную симуляцию траектории (brute-force перебор
        11 кандидатов с подсчётом реальных попаданий в блоки), а не
        сравнение углов. Причина: при малых скоростях (speed=1) velocity
        квантуется до целых пикселей, и угол отскока не может точно
        соответствовать целевому углу на кирпич — сравнение углов даёт
        ложный минимум.
        """
        # Всегда используем brute-force симуляцию траектории вместо
        # сравнения углов (см. докстринг выше).
        coords = getattr(game_state, "brick_coordinates", None)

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
                self.last_aim_hits = 0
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

        # КРИТИЧНО: Всегда используем brute-force симуляцию траектории,
        # а не сравнение углов. Причина: при малых скоростях (speed=1)
        # velocity квантуется до целых пикселей, и угол отскока не может
        # точно соответствовать целевому углу на кирпич. Сравнение углов
        # выбирает bounce_angle=-90° (vx=0) как "ближайший" к углу -84°
        # на кирпич, вместо bounce_angle=-45° (vx=1, vy=-1),
        # который фактически попадает в кирпич.
        return self._fallback_brute_force(
            intersection_point,
            game_state,
            trajectory_predictor,
            learning_system,
            cluster_offset,
            ml_probas,
        )

    def _fallback_brute_force(
        self,
        intersection_point,
        game_state,
        trajectory_predictor,
        learning_system,
        cluster_offset,
        ml_probas,
    ) -> float:
        """Перебор позиций платформы с полной симуляцией траектории.

        Оценка нормализуется по числу проверенных позиций, чтобы прямое
        прицеливание в центр кирпича (`_fallback_direct_aim`, offset≈0) не
        проигрывало из-за того, что его траектория короче и в неё попадает
        меньше промежуточных точек.
        """
        best_position = None
        best_score = -1.0
        best_hits = 0
        offsets = list(range(-50, 51, 10))

        bricks_to_target = list(game_state.remaining_bricks)

        for offset in offsets:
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
            raw_hits = self.evaluate_trajectory_effectiveness(
                after_bounce_trajectory, bricks_to_target
            )
            score = raw_hits / len(offsets)

            if learning_system is not None:
                features = {
                    "ball_speed": getattr(game_state, "ball_speed", 5),
                    "paddle_distance": abs(test_x - intersection_point.x),
                    "reaction_time": 0.5,
                }
                ml_prob = learning_system.predict_success_probability(features)
                if isinstance(ml_prob, (int, float)):
                    ml_probas[test_x] = ml_prob
                    score += ml_prob * 2

            if (
                isinstance(cluster_offset, (int, float))
                and cluster_offset != 0
            ):
                distance_to_cluster = abs(test_x - cluster_offset)
                cluster_bonus = max(0, 1.0 - distance_to_cluster / 100)
                score += cluster_bonus

            # Тайбрейк: при равной оценке предпочитаем позицию, при которой
            # мяч входит в блок глубже (центр, а не кромку). Это помогает
            # избежать скользящих ударов по краю блока.
            tie_score = score + min(raw_hits, 5) * 1e-4

            if tie_score > best_score:
                best_score = tie_score
                best_position = test_x
                best_hits = raw_hits

        # Если ни одна позиция не попала в блоки — прямое прицеливание в
        # центр ближайшего снизу блока.
        if best_hits <= 0 and bricks_to_target:
            self.last_aim_hits = 0
            direct = self._fallback_direct_aim(
                intersection_point, game_state, bricks_to_target
            )
            if direct is not None:
                return direct
            return intersection_point.x

        self.last_aim_hits = best_hits
        if best_position is None:
            return intersection_point.x
        return best_position

    def _fallback_direct_aim(
        self,
        intersection_point,
        game_state,
        bricks,
    ) -> float:
        """Прямое прицеливание: рассчитывает paddle_cx так, чтобы
        вектор отскока был направлен в центр кирпича."""
        paddle_width = getattr(game_state, "paddle_width", 120)
        paddle_half = paddle_width / 2

        # Берём нижний (ближайший к платформе) кирпич
        bricks_sorted = sorted(
            bricks,
            key=lambda b: -getattr(b, "y", getattr(b, "centery", 0)),
        )
        target = bricks_sorted[0]
        bx = getattr(target, "x", 0) + getattr(target, "width", 60) / 2
        by = getattr(target, "y", 0)

        dx = bx - intersection_point.x
        dy = by - intersection_point.y

        if dy >= 0:
            return intersection_point.x

        target_angle = math.atan2(dx, abs(dy))
        max_angle = math.atan2(paddle_half, 50)
        if max_angle <= 0:
            return intersection_point.x

        normalized = max(-max_angle, min(max_angle, target_angle))
        offset_ratio = normalized / max_angle
        paddle_cx = intersection_point.x - (offset_ratio * paddle_half)
        paddle_cx = max(
            self._paddle_half,
            min(self.screen_width - self._paddle_half, paddle_cx),
        )
        return paddle_cx
