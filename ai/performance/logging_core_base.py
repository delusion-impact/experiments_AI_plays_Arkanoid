"""
Модуль основного функционала логирования производительности AI системы
Содержит класс PerformanceLogger и утилиты для логирования действий
"""

import json
import os
import time
from datetime import datetime
from typing import Any, Dict, Optional

from ..game_state import GameState
from ..platform_utils import is_frozen
from .logging_core_base_part2 import PerformanceLoggerPart2Mixin
from .logging_core_utils import CustomJSONEncoder, get_ai_directory


class PerformanceLogger(PerformanceLoggerPart2Mixin):
    """Класс для логирования производительности AI системы"""

    def __init__(
        self,
        session_id: Optional[str] = None,
        enable_session_logging: bool = False,
    ):
        self.session_id = session_id or self._generate_session_id()
        self.session_start_time = time.time()
        self.actions_log = []
        self.game_results = []
        self.enable_session_logging = enable_session_logging

        self.logs_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "..",
            "logs",
            "ai",
        )
        try:
            os.makedirs(self.logs_dir, exist_ok=True)
        except (OSError, PermissionError) as e:
            print(
                f"Предупреждение: не удалось создать каталог логов {self.logs_dir}: {e}"
            )
            self.logs_dir = os.path.join("logs", "ai")
            os.makedirs(self.logs_dir, exist_ok=True)

        if self.enable_session_logging:
            self.session_log_file = os.path.join(
                self.logs_dir, f"session_{self.session_id}.json"
            )
        else:
            self.session_log_file = None

        self._cleanup_old_session_logs()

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
                        if not is_frozen():
                            print(
                                f"[LOG] Удален старый session лог при старте: {os.path.basename(file_path)}"
                            )
                    except Exception as e:
                        if not is_frozen():
                            print(
                                f"[LOG] Не удалось удалить старый лог {file_path}: {e}"
                            )
        except Exception as e:
            if not is_frozen():
                print(f"[LOG] Ошибка при очистке старых session логов: {e}")

    def _generate_session_id(self) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{timestamp}_{int(time.time() % 1000)}"

    def log_action(self, action_data: Dict[str, Any]):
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
            except Exception as e:
                if not is_frozen():
                    print(f"[WARNING] Ошибка автосохранения лога: {e}")

    def log_game_start(self, game_state: GameState):
        start_data = {
            "type": "game_start",
            "initial_bricks_count": len(game_state.remaining_bricks),
            "initial_ball_position": {
                "x": game_state.ball_position.x,
                "y": game_state.ball_position.y,
            },
            "initial_ball_velocity": {
                "x": game_state.ball_velocity.x,
                "y": game_state.ball_velocity.y,
            },
        }

        self.log_action(start_data)

    def log_game_end(
        self, game_state: GameState, success: bool, final_score: int
    ):
        if success:
            bricks_remaining = 0
        else:
            bricks_remaining = len(game_state.remaining_bricks)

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


    def save_session_log(self):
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
                    session_data,
                    f,
                    cls=CustomJSONEncoder,
                    ensure_ascii=False,
                    indent=2,
                )
        except (PermissionError, OSError):
            pass
        except TypeError as e:
            if not is_frozen():
                print(f"[LOG] Ошибка сериализации данных лога сессии: {e}")

    def save_game_result(self, game_result: Dict[str, Any]):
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
            except OSError as e:
                if not is_frozen():
                    print(
                        f"[LOG] Не удалось загрузить результаты игр из файла {results_file}: {e}"
                    )
                existing_results = []
            except json.JSONDecodeError as e:
                if not is_frozen():
                    print(
                        f"[LOG] Некорректный формат JSON в файле результатов игр {results_file}: {e}"
                    )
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
        except OSError as e:
            if not is_frozen():
                print(
                    f"[LOG] Не удалось сохранить результаты игр в файл {results_file}: {e}"
                )
        except TypeError as e:
            if not is_frozen():
                print(
                    f"[LOG] Ошибка сериализации при сохранении результатов игр: {e}"
                )
