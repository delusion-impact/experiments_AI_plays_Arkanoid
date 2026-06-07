"""
Storage methods for PerformanceLogger: session log save/load and game results.
"""

import json
import logging
import os
import time
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class PerformanceLoggerStorageMixin:
    """Mixin with storage methods for PerformanceLogger."""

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

        from .loggers_async import _CustomJSONEncoder

        try:
            with open(self.session_log_file, "w", encoding="utf-8") as f:
                json.dump(
                    session_data,
                    f,
                    cls=_CustomJSONEncoder,
                    ensure_ascii=False,
                    indent=2,
                )
        except OSError as e:
            logger.warning(
                f"Не удалось сохранить лог сессии в файл "
                f"{self.session_log_file}: {e}"
            )
        except TypeError as e:
            logger.warning(
                f"Ошибка сериализации данных лога сессии: {e}"
            )

    def get_recent_actions(
        self, count: int = 10
    ) -> List[Dict[str, Any]]:
        return self.actions_log[-count:] if self.actions_log else []

    def save_game_result(self, game_result: Dict[str, Any]):
        from .loggers_async import _CustomJSONEncoder, _get_ai_directory

        ai_dir = _get_ai_directory()
        analysis_dir = os.path.join(ai_dir, "analysis")
        try:
            os.makedirs(analysis_dir, exist_ok=True)
        except (OSError, PermissionError):
            analysis_dir = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "analysis"
            )
            os.makedirs(analysis_dir, exist_ok=True)
        results_file = os.path.join(
            analysis_dir, "all_game_results.json"
        )

        existing_results = []
        if os.path.exists(results_file):
            try:
                with open(results_file, "r", encoding="utf-8") as f:
                    existing_results = json.load(f)
            except OSError as e:
                logger.warning(
                    f"Не удалось загрузить результаты игр из файла "
                    f"{results_file}: {e}"
                )
                existing_results = []
            except json.JSONDecodeError as e:
                logger.warning(
                    "Некорректный формат JSON в файле "
                    f"результатов игр {results_file}: {e}"
                )
                existing_results = []

        existing_results.append(game_result)

        try:
            with open(results_file, "w", encoding="utf-8") as f:
                json.dump(
                    existing_results,
                    f,
                    cls=_CustomJSONEncoder,
                    ensure_ascii=False,
                    indent=2,
                )
        except OSError as e:
            logger.warning(
                f"Не удалось сохранить результаты игр в файл "
                f"{results_file}: {e}"
            )
        except TypeError as e:
            logger.warning(
                f"Ошибка сериализации результатов игр: {e}"
            )
