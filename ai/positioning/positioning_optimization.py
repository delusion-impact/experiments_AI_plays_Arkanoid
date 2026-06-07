"""
Модуль оптимизации позиционирования платформы в AIPlayer.
Содержит продвинутые методы оптимизации позиций для максимального разрушения.
"""

from typing import Optional

from ..ai_player_protocol import AIPlayerProtocol


class PositioningOptimizationMixin(AIPlayerProtocol):
    """
    Миксин для методов оптимизации позиционирования платформы.
    Добавляет продвинутые методы для прицеливания в блоки и максимизации разрушений.
    """

    def _force_target_brick_from_coordinates(
        self, landing_x: float
    ) -> Optional[float]:
        """
        Принудительно находит позицию платформы для прицеливания в блок, используя координаты из brick_coordinates.
        """
        if not self.current_game_state:
            return None

        brick_coordinates = self.targeting_system.brick_coordinates
        if not brick_coordinates:
            if (
                self.current_game_state
                and self.current_game_state.remaining_bricks
            ):
                brick_coordinates = []
                for brick in self.current_game_state.remaining_bricks:
                    brick_x = getattr(brick, "x", 0)
                    brick_y = getattr(brick, "y", 0)
                    brick_width = getattr(
                        brick, "width", self.config.brick.default_width
                    )
                    brick_coordinates.append(
                        {
                            "x": brick_x + brick_width / 2,
                            "y": brick_y,
                            "brick": brick,
                        }
                    )

        if not brick_coordinates:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        paddle_half_width = self.paddle_width / 2

        intersection_point = (
            self.trajectory_predictor.predict_paddle_intersection(
                self.current_game_state, paddle_y
            )
        )

        if intersection_point is None:
            return None

        best_position: Optional[float] = None
        best_score = -float("inf")

        sorted_bricks = sorted(
            brick_coordinates,
            key=lambda b: (-b.get("y", 0), abs(b.get("x", 0) - landing_x)),
        )

        for brick_info in sorted_bricks[:10]:
            brick_x = brick_info.get("x", 0)
            brick_y = brick_info.get("y", 0)
            brick_obj = brick_info.get("brick")

            if brick_obj is None:
                continue

            brick_width = getattr(
                brick_obj, "width", self.config.brick.default_width
            )
            brick_height = getattr(brick_obj, "height", 20)
            brick_center_x = brick_x
            brick_center_y = brick_y

            dx = brick_center_x - intersection_point.x
            dy = brick_center_y - paddle_y

            if dy <= 0:
                continue

            required_offset = max(
                -1.0, min(1.0, dx / (paddle_half_width * 1.5))
            )
            bounce_x = intersection_point.x - (
                required_offset * paddle_half_width
            )
            paddle_position = bounce_x

            min_position = paddle_half_width
            from ai.config import PaddleConfig

            boundary_offset = (
                self.config.paddle.boundary_offset
                if hasattr(self, "config")
                else PaddleConfig.boundary_offset
            )
            max_position = (
                self.screen_width - paddle_half_width - boundary_offset
            )
            paddle_position = max(
                min_position, min(max_position, paddle_position)
            )

            after_bounce_trajectory = (
                self.trajectory_predictor.predict_after_bounce_trajectory(
                    self.current_game_state,
                    intersection_point,
                    intersection_point.x,
                    paddle_center_x=paddle_position,
                )
            )

            will_hit = False
            ball_radius = self.config.ball.radius
            for point in after_bounce_trajectory:
                if not hasattr(point, "x") or not hasattr(point, "y"):
                    continue

                if (
                    brick_x - brick_width / 2 - ball_radius
                    <= point.x
                    <= brick_x + brick_width / 2 + ball_radius
                    and brick_y - ball_radius
                    <= point.y
                    <= brick_y + brick_height + ball_radius
                ):
                    will_hit = True
                    break

            if will_hit:
                distance_to_paddle = paddle_y - brick_y
                score = 10000.0 / max(distance_to_paddle, 1)

                if brick_y > 200:
                    score += 5000.0

                current_paddle_x = self.current_game_state.paddle_position.x
                movement_distance = abs(paddle_position - current_paddle_x)
                score -= movement_distance * 0.1

                if score > best_score:
                    best_score = score
                    best_position = paddle_position

        if best_position is not None:
            return float(best_position)

        if brick_coordinates:
            closest_brick = min(
                brick_coordinates,
                key=lambda b: (
                    paddle_y - b.get("y", 0),
                    abs(b.get("x", 0) - landing_x),
                ),
            )

            brick_center_x = float(closest_brick.get("x", 0))
            dx = brick_center_x - landing_x
            required_offset = max(
                -1.0, min(1.0, dx / (paddle_half_width * 1.5))
            )
            best_position = landing_x - (required_offset * paddle_half_width)

            from ai.config import PaddleConfig

            boundary_offset = (
                self.config.paddle.boundary_offset
                if hasattr(self, "config")
                else PaddleConfig.boundary_offset
            )
            min_position = paddle_half_width
            max_position = (
                self.screen_width - paddle_half_width - boundary_offset
            )
            best_position = max(min_position, min(max_position, best_position))

            return float(best_position)

        return None

    def _calculate_position_for_max_destruction(
        self, landing_x: float
    ) -> Optional[float]:
        """
        Вычисляет оптимальную позицию платформы для максимизации разрушений в следующем цикле.
        """
        if not self.current_game_state:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        paddle_half_width = self.paddle_width / 2

        test_offsets = [-1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0]
        best_destruction_count = 0
        best_position = None

        intersection_point = (
            self.trajectory_predictor.predict_paddle_intersection(
                self.current_game_state, paddle_y
            )
        )

        if intersection_point is None:
            return None

        for offset in test_offsets:
            bounce_x = landing_x - (offset * paddle_half_width)

            min_bounce_x = (
                paddle_half_width + self.config.paddle.boundary_offset
            )
            max_bounce_x = (
                self.screen_width
                - paddle_half_width
                - self.config.paddle.boundary_offset
            )
            bounce_x = max(min_bounce_x, min(max_bounce_x, bounce_x))

            after_bounce_trajectory = (
                self.trajectory_predictor.predict_after_bounce_trajectory(
                    self.current_game_state,
                    intersection_point,
                    intersection_point.x,
                    paddle_center_x=bounce_x,
                )
            )

            destruction_count = self._count_bricks_in_trajectory(
                after_bounce_trajectory,
                self.current_game_state.remaining_bricks,
            )

            if destruction_count > best_destruction_count:
                best_destruction_count = destruction_count
                best_position = bounce_x

        if best_position is not None:
            from ai.config import PaddleConfig

            boundary_offset = (
                self.config.paddle.boundary_offset
                if hasattr(self, "config")
                else PaddleConfig.boundary_offset
            )
            min_position = paddle_half_width
            max_position = (
                self.screen_width - paddle_half_width - boundary_offset
            )
            best_position = max(min_position, min(max_position, best_position))
            return float(best_position)

        return None
