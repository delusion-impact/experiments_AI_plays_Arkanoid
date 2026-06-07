"""
Part 2 of logging_core_base — additional PerformanceLogger methods.
"""

from typing import Any, Dict, List, Optional


class PerformanceLoggerPart2Mixin:
    def log_ball_paddle_positions(
        self,
        ball_x: float,
        ball_y: float,
        ball_vel_x: float,
        ball_vel_y: float,
        paddle_x: float,
        paddle_y: float,
        paddle_width: float,
        paddle_height: float,
        event_type: str = "frame_update",
    ):
        paddle_centerx = paddle_x + paddle_width / 2
        paddle_centery = paddle_y + paddle_height / 2

        horizontal_sync = (
            abs(ball_x - paddle_centerx) < 5
        )
        vertical_stationary = (
            abs(ball_vel_y) < 0.1
        )
        ball_inside_paddle = (
            paddle_x <= ball_x <= paddle_x + paddle_width
            and paddle_y <= ball_y <= paddle_y + paddle_height
        )
        ball_very_close = (
            abs(ball_x - paddle_centerx) < paddle_width / 2 + 10
            and abs(ball_y - paddle_y)
            < 20
        )

        sticking_detected = (
            (horizontal_sync or ball_inside_paddle or ball_very_close)
            and vertical_stationary
            and event_type
            != "BALL_STUCK_FIXED"
        )

        position_data = {
            "type": "ball_paddle_positions",
            "event_type": event_type,
            "ball": {
                "centerx": ball_x,
                "centery": ball_y,
                "velocity_x": ball_vel_x,
                "velocity_y": ball_vel_y,
            },
            "paddle": {
                "x": paddle_x,
                "y": paddle_y,
                "centerx": paddle_centerx,
                "centery": paddle_centery,
                "width": paddle_width,
                "height": paddle_height,
                "top": paddle_y,
                "bottom": paddle_y + paddle_height,
                "left": paddle_x,
                "right": paddle_x + paddle_width,
            },
            "distance": {
                "ball_to_paddle_top": (
                    ball_y - paddle_y
                    if ball_y > paddle_y
                    else paddle_y - ball_y
                ),
                "ball_above_paddle": ball_y < paddle_y,
                "ball_below_paddle": ball_y > paddle_y + paddle_height,
                "horizontal_distance": abs(ball_x - paddle_centerx),
                "vertical_distance": abs(ball_y - paddle_y),
            },
            "sticking_detection": {
                "sticking_detected": sticking_detected,
                "horizontal_sync": horizontal_sync,
                "vertical_stationary": vertical_stationary,
                "ball_inside_paddle": ball_inside_paddle,
                "ball_very_close": ball_very_close,
                "horizontal_diff": ball_x - paddle_centerx,
                "vertical_diff": ball_y - paddle_y,
            },
        }

        if sticking_detected and event_type == "frame_update":
            position_data["event_type"] = "BALL_STICKING_DETECTED"

        self.log_action(position_data)

    def log_trajectory_prediction(
        self,
        predicted_trajectory: List[Dict],
        actual_result: Optional[Dict] = None,
    ):
        trajectory_data = {
            "type": "trajectory_prediction",
            "predicted_points_count": len(predicted_trajectory),
            "predicted_trajectory": predicted_trajectory,
            "actual_result": actual_result,
        }

        self.log_action(trajectory_data)

    def log_brick_interaction(
        self,
        brick_hit: bool,
        bricks_destroyed: List[Dict],
        predicted_bricks: Optional[List[Dict]] = None,
    ):
        interaction_data = {
            "type": "brick_interaction",
            "brick_hit": brick_hit,
            "bricks_destroyed": bricks_destroyed,
            "destroyed_count": len(bricks_destroyed),
            "predicted_bricks": predicted_bricks,
            "prediction_accuracy": (
                self._calculate_prediction_accuracy(
                    bricks_destroyed, predicted_bricks
                )
                if predicted_bricks
                else None
            ),
        }

        self.log_action(interaction_data)

    def log_decision_making(
        self,
        decision_reason: str,
        considered_options: List[Dict],
        chosen_option: Dict,
        decision_confidence: float,
    ):
        decision_data = {
            "type": "decision_making",
            "decision_reason": decision_reason,
            "considered_options_count": len(considered_options),
            "chosen_option": chosen_option,
            "decision_confidence": decision_confidence,
        }

        self.log_action(decision_data)

    def log_performance_metrics(self, metrics: Dict[str, float]):
        metrics_data = {"type": "performance_metrics", **metrics}
        self.log_action(metrics_data)

    def _calculate_prediction_accuracy(
        self,
        actual_bricks: List[Dict],
        predicted_bricks: Optional[List[Dict]]
    ) -> float:
        if not predicted_bricks:
            return 0.0

        actual_brick_positions = set(
            (getattr(brick, "x", 0), getattr(brick, "y", 0))
            for brick in actual_bricks
        )
        predicted_brick_positions = set(
            (getattr(brick, "x", 0), getattr(brick, "y", 0))
            for brick in predicted_bricks
        )

        if not actual_brick_positions:
            return 1.0 if not predicted_brick_positions else 0.0

        correct_predictions = len(
            actual_brick_positions & predicted_brick_positions
        )
        return correct_predictions / len(actual_brick_positions)
