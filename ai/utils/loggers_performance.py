"""
Логирование производительности с метриками.

Содержит класс PerformanceLogger — наследник AsyncLogger для метрик
производительности AI.
"""

import os
import time
from typing import Any, Dict, List, Optional

from ..platform_utils import _extract_bundled_ai_files

from .loggers_async import AsyncLogger
from .loggers_storage import PerformanceLoggerStorageMixin


class PerformanceLogger(AsyncLogger, PerformanceLoggerStorageMixin):
    """
    Наследник AsyncLogger для метрик производительности.

    Добавляет функциональность логирования действий AI, результатов игр
    и различных метрик производительности с сохранением асинхронного логирования.
    """

    def __init__(
        self,
        session_id: Optional[str] = None,
        enable_session_logging: bool = False,
    ):
        super().__init__()

        self.session_id = session_id or self._generate_session_id()
        self.session_start_time = time.time()
        self.actions_log: List[Dict[str, Any]] = []
        self.game_results: List[Dict[str, Any]] = []
        self.enable_session_logging = enable_session_logging
        self.MAX_LOG_BUFFER_SIZE = (
            1000
        )

        self.logs_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "..",
            "logs",
            "ai",
        )
        try:
            os.makedirs(self.logs_dir, exist_ok=True)
        except (OSError, PermissionError):
            self.logs_dir = os.path.join("logs", "ai")
            os.makedirs(self.logs_dir, exist_ok=True)

        if self.enable_session_logging:
            self.session_log_file = os.path.join(
                self.logs_dir, f"session_{self.session_id}.json"
            )
        else:
            self.session_log_file = None

        self._cleanup_old_session_logs()

    def _generate_session_id(self) -> str:
        from datetime import datetime

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{timestamp}_{int(time.time() % 1000)}"

    def _cleanup_old_session_logs(self):
        try:
            if not os.path.exists(self.logs_dir):
                return

            session_files = []
            for file in os.listdir(self.logs_dir):
                if file.startswith("session_") and file.endswith(".json"):
                    file_path = os.path.join(self.logs_dir, file)
                    try:
                        mtime = os.path.getmtime(file_path)
                        session_files.append((mtime, file_path))
                    except Exception:
                        session_files.append((0, file_path))

            session_files.sort(key=lambda x: x[0])

            if len(session_files) > 1:
                for mtime, file_path in session_files[:-1]:
                    try:
                        os.remove(file_path)
                    except Exception:
                        pass
        except Exception:
            pass

    def log_action(self, action_data: Dict[str, Any]):
        if not self.enable_session_logging:
            return

        log_entry = {
            "timestamp": time.time(),
            "session_time": time.time() - self.session_start_time,
            **action_data,
        }

        self.actions_log.append(log_entry)

        if len(self.actions_log) > self.MAX_LOG_BUFFER_SIZE:
            self.actions_log = self.actions_log[
                -self.MAX_LOG_BUFFER_SIZE // 2:
            ]

        if len(self.actions_log) % 100 == 0:
            try:
                self.save_session_log()
            except Exception:
                pass

    def log_game_start(self, game_state: Any):
        try:
            start_data = {
                "type": "game_start",
                "initial_bricks_count": (
                    len(game_state.remaining_bricks)
                    if hasattr(game_state, "remaining_bricks")
                    else 0
                ),
                "initial_ball_position": {
                    "x": (
                        game_state.ball_position.x
                        if hasattr(game_state, "ball_position")
                        else 0
                    ),
                    "y": (
                        game_state.ball_position.y
                        if hasattr(game_state, "ball_position")
                        else 0
                    ),
                },
                "initial_ball_velocity": {
                    "x": (
                        game_state.ball_velocity.x
                        if hasattr(game_state, "ball_velocity")
                        else 0
                    ),
                    "y": (
                        game_state.ball_velocity.y
                        if hasattr(game_state, "ball_velocity")
                        else 0
                    ),
                },
            }
            self.log_action(start_data)
        except Exception:
            pass

    def log_game_end(self, game_state: Any, success: bool, final_score: int):
        try:
            if success:
                bricks_remaining = 0
            else:
                bricks_remaining = (
                    len(game_state.remaining_bricks)
                    if hasattr(game_state, "remaining_bricks")
                    else 0
                )

            end_data = {
                "type": "game_end",
                "success": success,
                "final_score": final_score,
                "final_bricks_remaining": bricks_remaining,
                "game_duration": time.time() - self.session_start_time,
                "total_actions": len(self.actions_log),
            }

            self.log_action(end_data)
            self.game_results.append(end_data)
            self.save_game_result(end_data)
        except Exception:
            pass

    def log_paddle_movement(
        self, from_x: int, to_x: int, reason: str, confidence: float = 1.0
    ):
        movement_data = {
            "type": "paddle_movement",
            "from_position": from_x,
            "to_position": to_x,
            "movement_distance": abs(to_x - from_x),
            "reason": reason,
            "confidence": confidence,
        }
        self.log_action(movement_data)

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
            },
        }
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


