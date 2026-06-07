"""
Консолидированный модуль логирования для AI системы.

Содержит классы AsyncLogger и PerformanceLogger для устранения дублирования
кода из нескольких файлов (async_logging_handler.py, buffered_logger.py,
performance_logger.py).

Основные классы:
- AsyncLogger: обёртка для всех async логирования
- PerformanceLogger: наследник для метрик производительности
"""

import json
import logging
import logging.handlers
import os
import queue
import sys
import threading
import time
from typing import Any, Dict, List, Optional

from ..platform_utils import _extract_bundled_ai_files

# ============================================================================
# Async Logger - Основная обёртка для асинхронного логирования
# ============================================================================


class AsyncLogger:
    """
    Обёртка для всех async логирования.

    Использует QueueHandler и QueueListener для записи логов в отдельном потоке,
    что предотвращает блокировку основного игрового цикла.
    """

    def __init__(self):
        self.log_queue: Optional[queue.Queue] = None
        self.queue_handler: Optional[logging.handlers.QueueHandler] = None
        self.queue_listener: Optional[logging.handlers.QueueListener] = None
        self._listener_thread: Optional[threading.Thread] = None
        self._is_setup: bool = False

    def setup_async_logging(
        self,
        file_handler: logging.Handler,
        log_level: int = logging.INFO,
        logger: Optional[logging.Logger] = None,
    ) -> logging.Logger:
        """
        Настраивает асинхронное логирование.

        Args:
            file_handler: Handler для записи в файл (например, RotatingLinesFileHandler)
            log_level: Уровень логирования
            logger: Логгер для настройки (если None, используется root logger)

        Returns:
            Настроенный логгер
        """
        # Если уже настроено, не настраиваем повторно
        if self._is_setup:
            return logger or logging.getLogger()

        # Создаем очередь для логов
        self.log_queue = queue.Queue(-1)  # Неограниченная очередь

        # Создаем QueueHandler, который будет отправлять логи в очередь
        self.queue_handler = logging.handlers.QueueHandler(self.log_queue)
        self.queue_handler.setLevel(log_level)

        # Создаем QueueListener, который будет обрабатывать логи в отдельном потоке
        self.queue_listener = logging.handlers.QueueListener(
            self.log_queue, file_handler, respect_handler_level=True
        )

        # Запускаем listener
        self.queue_listener.start()
        self._is_setup = True

        # Используем переданный logger или root logger
        target_logger = logger or logging.getLogger()
        target_logger.setLevel(log_level)

        # Добавляем QueueHandler к логгеру
        target_logger.addHandler(self.queue_handler)

        return target_logger

    def stop(self) -> None:
        """
        Останавливает асинхронное логирование.
        Должен вызываться при завершении программы.
        """
        if self.queue_listener:
            self.queue_listener.stop()
            self.queue_listener = None

        if self.queue_handler:
            self.queue_handler = None

        if self.log_queue:
            # Очищаем очередь
            try:
                while True:
                    self.log_queue.get_nowait()
            except queue.Empty:
                pass
            self.log_queue = None

        self._is_setup = False

    def is_setup(self) -> bool:
        """Проверяет, настроено ли асинхронное логирование."""
        return self._is_setup


# ============================================================================
# Performance Logger - Логирование производительности с метриками
# ============================================================================


def _get_ai_directory() -> str:
    """Определяет каталог для AI файлов (логи и модели)."""

    def is_frozen():
        return getattr(sys, "frozen", False)

    # Для разработки (запуск из IDE) всегда используем ai в корне проекта
    if not is_frozen():
        current_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
        ai_dir = os.path.join(current_dir, "ai")
        return ai_dir

    # Для exe файлов пытаемся использовать LOCALAPPDATA
    try:
        localappdata = os.environ.get("LOCALAPPDATA")
        if localappdata:
            game_dir = os.path.join(localappdata, "Games", "Arkanoid")
            ai_dir = os.path.join(game_dir, "ai")
            try:
                os.makedirs(ai_dir, exist_ok=True)
            except (OSError, PermissionError):
                pass
            _extract_bundled_ai_files(ai_dir)
            return ai_dir
    except (OSError, TypeError, ValueError):
        pass

    # Fallback для exe: директория exe файла
    exe_dir = os.path.dirname(sys.executable)
    ai_dir = os.path.join(exe_dir, "ai")
    try:
        os.makedirs(ai_dir, exist_ok=True)
    except (OSError, PermissionError):
        pass
    _extract_bundled_ai_files(ai_dir)
    return ai_dir


class _CustomJSONEncoder(json.JSONEncoder):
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


class PerformanceLogger(AsyncLogger):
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
        # Инициализация базового класса AsyncLogger
        super().__init__()

        # Данные сессии
        self.session_id = session_id or self._generate_session_id()
        self.session_start_time = time.time()
        self.actions_log: List[Dict[str, Any]] = []
        self.game_results: List[Dict[str, Any]] = []
        self.enable_session_logging = enable_session_logging
        self.MAX_LOG_BUFFER_SIZE = (
            1000  # Ограничение буфера для предотвращения утечки памяти
        )

        # Создаем директорию для логов если её нет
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

        # Файл для сохранения логов сессии (только если включено)
        if self.enable_session_logging:
            self.session_log_file = os.path.join(
                self.logs_dir, f"session_{self.session_id}.json"
            )
        else:
            self.session_log_file = None

        # Очищаем старые session логи при старте
        self._cleanup_old_session_logs()

    def _generate_session_id(self) -> str:
        """Генерирует уникальный ID сессии."""
        from datetime import datetime

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{timestamp}_{int(time.time() % 1000)}"

    def _cleanup_old_session_logs(self):
        """
        Очищает старые session логи при старте, оставляя только последний.
        """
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

            # Сортируем по времени модификации
            session_files.sort(key=lambda x: x[0])

            # Удаляем все session файлы, кроме последнего
            if len(session_files) > 1:
                for mtime, file_path in session_files[:-1]:
                    try:
                        os.remove(file_path)
                    except Exception:
                        pass
        except Exception:
            pass

    def log_action(self, action_data: Dict[str, Any]):
        """
        Логирует действие AI.

        Args:
            action_data: Данные о действии
        """
        if not self.enable_session_logging:
            return

        log_entry = {
            "timestamp": time.time(),
            "session_time": time.time() - self.session_start_time,
            **action_data,
        }

        self.actions_log.append(log_entry)

        # Ограничение размера буфера для предотвращения утечки памяти
        if len(self.actions_log) > self.MAX_LOG_BUFFER_SIZE:
            self.actions_log = self.actions_log[
                -self.MAX_LOG_BUFFER_SIZE // 2 :
            ]

        # Автосохранение каждые 100 действий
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
        """Логирует окончание игры."""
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
        event_type: str = "frame_update",
    ):
        """Логирует координаты мяча и платформы."""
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
        """Логирует предсказание траектории."""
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
        """Логирует процесс принятия решений."""
        decision_data = {
            "type": "decision_making",
            "decision_reason": decision_reason,
            "considered_options_count": len(considered_options),
            "chosen_option": chosen_option,
            "decision_confidence": decision_confidence,
        }
        self.log_action(decision_data)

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
                    session_data,
                    f,
                    cls=_CustomJSONEncoder,
                    ensure_ascii=False,
                    indent=2,
                )
        except OSError as e:
            logger.warning(
                f"Не удалось сохранить лог сессии в файл {self.session_log_file}: {e}"
            )
        except TypeError as e:
            logger.warning(f"Ошибка сериализации данных лога сессии: {e}")

    def get_recent_actions(self, count: int = 10) -> List[Dict[str, Any]]:
        """
        Возвращает последние N записанных действий.
        Метод для обратной совместимости со старыми тестами.

        Args:
            count: Количество последних действий для возврата

        Returns:
            Список последних действий
        """
        return self.actions_log[-count:] if self.actions_log else []

    def save_game_result(self, game_result: Dict[str, Any]):
        """Сохраняет результат игры в общий файл."""
        ai_dir = _get_ai_directory()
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
                logger.warning(
                    f"Не удалось загрузить результаты игр из файла {results_file}: {e}"
                )
                existing_results = []
            except json.JSONDecodeError as e:
                logger.warning(
                    f"Некорректный формат JSON в файле результатов игр {results_file}: {e}"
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
                f"Не удалось сохранить результаты игр в файл {results_file}: {e}"
            )
        except TypeError as e:
            logger.warning(f"Ошибка сериализации результатов игр: {e}")


# ============================================================================
# Глобальные функции для обратной совместимости
# ============================================================================

# Глобальный экземпляр для управления асинхронным логированием
_async_logging_setup: Optional[AsyncLogger] = None


def get_async_logging_setup() -> AsyncLogger:
    """Получает глобальный экземпляр AsyncLogger."""
    global _async_logging_setup
    if _async_logging_setup is None:
        _async_logging_setup = AsyncLogger()
    return _async_logging_setup


def stop_async_logging() -> None:
    """Останавливает асинхронное логирование."""
    global _async_logging_setup
    if _async_logging_setup:
        _async_logging_setup.stop()
        _async_logging_setup = None


# ============================================================================
# Экспорт
# ============================================================================

# Реэкспорт из оригинальных модулей (после удаления дубликатов)
from ..metrics.reaction_metrics import (
    HUMAN_REACTION_TIME_AVG_MS,
    HUMAN_REACTION_TIME_MAX_MS,
    HUMAN_REACTION_TIME_MIN_MS,
    ReactionEvent,
    ReactionMetrics,
    ReactionTimeTracker,
    create_reaction_time_tracker,
)

# Константы
DEFAULT_FPS = 60


# Классы логирования
class BufferedLogger(logging.Logger):
    """Заглушка для обратной совместимости"""

    pass


class BufferedLoggerAdapter(logging.LoggerAdapter):
    """Заглушка для обратной совместимости"""

    pass


__all__ = [
    "AsyncLogger",
    "PerformanceLogger",
    "get_async_logging_setup",
    "stop_async_logging",
    # Реэкспорты из utils.logging
    "ReactionEvent",
    "ReactionMetrics",
    "ReactionTimeTracker",
    "create_reaction_time_tracker",
    "BufferedLogger",
    "BufferedLoggerAdapter",
    "HUMAN_REACTION_TIME_MIN_MS",
    "HUMAN_REACTION_TIME_AVG_MS",
    "HUMAN_REACTION_TIME_MAX_MS",
    "DEFAULT_FPS",
]
