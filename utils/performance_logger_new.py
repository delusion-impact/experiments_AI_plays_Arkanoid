"""
Логирование производительности.
"""

import logging
import os
import sys
import time
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

from utils.async_logging_handler import AsyncLogger


def get_ai_directory() -> str:
    """Определяет каталог для AI файлов (логи и модели)."""

    def is_frozen():
        return getattr(sys, "frozen", False)

    if not is_frozen():
        current_dir = os.path.dirname(os.path.abspath(__file__))
        ai_dir = os.path.join(current_dir, "ai")
        return ai_dir

    try:
        localappdata = os.environ.get("LOCALAPPDATA")
        if localappdata:
            game_dir = os.path.join(localappdata, "Games", "Arkanoid")
            ai_dir = os.path.join(game_dir, "ai")
            try:
                os.makedirs(ai_dir, exist_ok=True)
            except (OSError, PermissionError):
                pass
            return ai_dir
    except:
        pass

    exe_dir = os.path.dirname(sys.executable)
    ai_dir = os.path.join(exe_dir, "ai")
    try:
        os.makedirs(ai_dir, exist_ok=True)
    except (OSError, PermissionError):
        pass
    return ai_dir


class CustomJSONEncoder(json.JSONEncoder):
    """Кастомный JSON encoder для сериализации Point и других объектов."""

    def default(self, obj: Any) -> Any:
        try:
            from ai.game_state import Point
            if isinstance(obj, Point):
                return {"x": obj.x, "y": obj.y}
        except ImportError:
            pass

        try:
            import pygame
            if isinstance(obj, pygame.Rect):
                return {
                    "x": obj.x,
                    "y": obj.y,
                    "width": obj.width,
                    "height": obj.height,
                    "centerx": obj.centerx,
                    "centery": obj.centery,
                }
        except ImportError:
            pass

        return super().default(obj)


class PerformanceLogger:
    """Класс для логирования производительности AI системы."""

    def __init__(
        self, session_id: Optional[str] = None, enable_session_logging: bool = False
    ):
        self._async_logger = AsyncLogger()
        self.session_id = session_id or self._generate_session_id()
        self.session_start_time = time.time()
        self.actions_log = []
        self.game_results = []
        self.enable_session_logging = enable_session_logging

        ai_dir = get_ai_directory()
        self.logs_dir = os.path.join(ai_dir, "logs")
        try:
            os.makedirs(self.logs_dir, exist_ok=True)
        except (OSError, PermissionError) as e:
            self.logs_dir = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "logs"
            )
            os.makedirs(self.logs_dir, exist_ok=True)

        if self.enable_session_logging:
            self.session_log_file = os.path.join(
                self.logs_dir, f"session_{self.session_id}.json"
            )
        else:
            self.session_log_file = None

        self._cleanup_old_session_logs()

    def _generate_session_id(self) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{timestamp}_{int(time.time() % 1000)}"

    def _cleanup_old_session_logs(self):
        """Очищает старые session логи при старте."""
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
        """Логирует действие AI."""
        if not self.enable_session_logging:
            return

        log_entry = {
            "timestamp": time.time(),
            "session_time": time.time() - self.session_start_time,
            **action_data,
        }

        self.actions_log.append(log_entry)

        if len(self.actions_log) % 100 == 0:
            try:
                self.save_session_log()
            except Exception:
                pass

    def log_game_start(self, game_state: Any):
        """Логирует начало новой игры."""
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
            }
            self.log_action(start_data)
        except Exception:
            pass

    def log_game_end(self, game_state: Any, success: bool, final_score: int):
        """Логирует окончание игры."""
        try:
            bricks_remaining = (
                0
                if success
                else (
                    len(game_state.remaining_bricks)
                    if hasattr(game_state, "remaining_bricks")
                    else 0
                )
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
        """Логирует движение платформы."""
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
        reason: str,
    ):
        """Логирует позиции мяча и платформы."""
        try:
            position_data = {
                "type": "ball_paddle_positions",
                "ball": {
                    "x": ball_x,
                    "y": ball_y,
                    "vel_x": ball_vel_x,
                    "vel_y": ball_vel_y,
                },
                "paddle": {
                    "x": paddle_x,
                    "y": paddle_y,
                    "width": paddle_width,
                    "height": paddle_height,
                },
                "reason": reason,
            }
            self.log_action(position_data)
        except Exception:
            pass

    def log_trajectory_prediction(self, trajectory: List[Dict[str, float]]):
        """Логирует предсказание траектории мяча."""
        try:
            trajectory_data = {
                "type": "trajectory_prediction",
                "trajectory": trajectory,
                "points_count": len(trajectory) if trajectory else 0,
            }
            self.log_action(trajectory_data)
        except Exception:
            pass

    def log_performance_metrics(self, metrics: Dict[str, float]):
        """Логирует метрики производительности."""
        metrics_data = {"type": "performance_metrics", **metrics}
        self.log_action(metrics_data)

    def save_session_log(self):
        """Сохраняет логи сессии в файл."""
        if not self.enable_session_logging or not self.session_log_file:
            return

        session_data = {
            "session_id": self.session_id,
            "session_start": self.session_start_time,
            "session_end": time.time(),
            "total_duration": time.time() - self.session_start_time,
            "total_actions": len(self.actions_log),
            "actions": self.actions_log,
            "game_results": self.game_results,
        }

        try:
            with open(self.session_log_file, "w", encoding="utf-8") as f:
                json.dump(
                    session_data, f, cls=CustomJSONEncoder, ensure_ascii=False, indent=2
                )
        except Exception:
            pass

    def save_game_result(self, game_result: Dict[str, Any]):
        """Сохраняет результат игры в общий файл."""
        ai_dir = get_ai_directory()
        analysis_dir = os.path.join(ai_dir, "analysis")
        try:
            os.makedirs(analysis_dir, exist_ok=True)
        except (OSError, PermissionError):
            analysis_dir = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "analysis"
            )
            os.makedirs(analysis_dir, exist_ok=True)
        results_file = os.path.join(analysis_dir, "all_game_results.json")

        existing_results = []
        if os.path.exists(results_file):
            try:
                with open(results_file, "r", encoding="utf-8") as f:
                    existing_results = json.load(f)
            except Exception:
                existing_results = []

        existing_results.append(game_result)

        try:
            with open(results_file, "w", encoding="utf-8") as f:
                json.dump(
                    existing_results,
                    f,
                    cls=CustomJSONEncoder,
                    ensure_ascii=False,
                    indent=2,
                )
        except Exception:
            pass

    def stop(self) -> None:
        """Останавливает логирование."""
        self._async_logger.stop()

    def get_recent_actions(self, count: int = 10) -> List[Dict[str, Any]]:
        """Возвращает последние действия."""
        return self.actions_log[-count:] if self.actions_log else []
