"""
Консолидированный модуль логирования и метрик для AI платформы.

Содержит все логгеры и метрики в одном месте для упрощения импортов
и устранения дублирования кода.

Основные компоненты:
- AsyncLogger: обёртка для асинхронного логирования
- PerformanceLogger: логирование производительности с метриками
- BufferedLogger: буферизованный логгер для оптимизации I/O
- ReactionMetrics: метрики времени реакции
- PerformanceMetrics: метрики производительности
"""

import logging
import logging.handlers
import queue
import threading
import time
import json
import os
import sys
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
import statistics

# ============================================================================
# Async Logger - Асинхронное логирование с использованием QueueHandler
# ============================================================================

class AsyncLogger:
    """
    Обёртка для асинхронного логирования с использованием QueueHandler и QueueListener.
    
    Логи записываются в очередь и обрабатываются в отдельном потоке,
    что предотвращает блокировку основного потока игры.
    """

    def __init__(self):
        self.log_queue: Optional[queue.Queue] = None
        self.queue_handler: Optional[logging.handlers.QueueHandler] = None
        self.queue_listener: Optional[logging.handlers.QueueListener] = None
        self._listener_thread: Optional[threading.Thread] = None

    def setup_async_logging(
        self,
        file_handler: logging.Handler,
        log_level: int = logging.INFO,
        logger: Optional[logging.Logger] = None,
    ) -> logging.Logger:
        """
        Настраивает асинхронное логирование.

        Args:
            file_handler: Handler для записи в файл
            log_level: Уровень логирования
            logger: Логгер для настройки (если None, используется root logger)

        Returns:
            Настроенный логгер
        """
        if self.queue_listener is not None:
            return logger or logging.getLogger()

        self.log_queue = queue.Queue(-1)
        self.queue_handler = logging.handlers.QueueHandler(self.log_queue)
        self.queue_handler.setLevel(log_level)

        self.queue_listener = logging.handlers.QueueListener(
            self.log_queue, file_handler, respect_handler_level=True
        )
        self.queue_listener.start()

        target_logger = logger or logging.getLogger()
        target_logger.setLevel(log_level)
        target_logger.addHandler(self.queue_handler)

        return target_logger

    def stop(self) -> None:
        """Останавливает асинхронное логирование."""
        if self.queue_listener:
            self.queue_listener.stop()
            self.queue_listener = None

        if self.queue_handler:
            self.queue_handler = None

        if self.log_queue:
            try:
                while True:
                    self.log_queue.get_nowait()
            except queue.Empty:
                pass
            self.log_queue = None


# ============================================================================
# Buffered Logger - Буферизованный логгер для оптимизации I/O
# ============================================================================

class BufferedLogger:
    """
    Буферизованный логгер для оптимизации производительности.
    
    Накапливает сообщения в буфере и записывает их в файл за один раз,
    уменьшая количество операций ввода-вывода.
    """

    def __init__(self, buffer_size: int = 100, max_buffer_size: int = 1000):
        self.buffer: List[str] = []
        self.buffer_size = buffer_size
        self.max_buffer_size = max_buffer_size
        self._logger: Optional[logging.Logger] = None
        self._handler: Optional[logging.Handler] = None

    def set_logger(self, logger: logging.Logger, handler: logging.Handler) -> None:
        """Устанавливает логгер и handler для записи."""
        self._logger = logger
        self._handler = handler

    def log(self, level: int, message: str, *args, **kwargs) -> None:
        """Добавляет сообщение в буфер."""
        if self._logger is None:
            return

        formatted_message = self._logger._log.format(
            self._logger, level, message, args, **kwargs
        )
        self.buffer.append(formatted_message)

        if len(self.buffer) >= self.buffer_size:
            self.flush()

        if len(self.buffer) > self.max_buffer_size:
            self.flush()

    def flush(self) -> None:
        """Записывает весь буфер в файл за один раз."""
        if not self.buffer or self._handler is None:
            return

        try:
            for message in self.buffer:
                self._handler.emit(
                    logging.LogRecord(
                        name=self._logger.name,
                        level=logging.INFO,
                        pathname="",
                        lineno=0,
                        msg=message,
                        args=(),
                        exc_info=None,
                    )
                )
            self.buffer.clear()
        except Exception as e:
            self.buffer.clear()
            if self._logger is not None:
                self._logger.error(f"Ошибка при сбросе буферизованного логгера: {e}", exc_info=True)

    def debug(self, message: str, *args, **kwargs) -> None:
        self.log(logging.DEBUG, message, *args, **kwargs)

    def info(self, message: str, *args, **kwargs) -> None:
        self.log(logging.INFO, message, *args, **kwargs)

    def warning(self, message: str, *args, **kwargs) -> None:
        self.log(logging.WARNING, message, *args, **kwargs)

    def error(self, message: str, *args, **kwargs) -> None:
        self.log(logging.ERROR, message, *args, **kwargs)

    def critical(self, message: str, *args, **kwargs) -> None:
        self.log(logging.CRITICAL, message, *args, **kwargs)

    def __del__(self) -> None:
        self.flush()


class BufferedLoggerAdapter(logging.LoggerAdapter):
    """Адаптер логгера для BufferedLogger."""

    def __init__(self, logger: logging.Logger, buffered_logger: BufferedLogger):
        super().__init__(logger, {})
        self.buffered_logger = buffered_logger

    def debug(self, msg, *args, **kwargs) -> None:
        self.buffered_logger.debug(msg, *args, **kwargs)

    def info(self, msg, *args, **kwargs) -> None:
        self.buffered_logger.info(msg, *args, **kwargs)

    def warning(self, msg, *args, **kwargs) -> None:
        self.buffered_logger.warning(msg, *args, **kwargs)

    def error(self, msg, *args, **kwargs) -> None:
        self.buffered_logger.error(msg, *args, **kwargs)

    def critical(self, msg, *args, **kwargs) -> None:
        self.buffered_logger.critical(msg, *args, **kwargs)

    def log(self, level, msg, *args, **kwargs) -> None:
        self.buffered_logger.log(level, msg, *args, **kwargs)

    def exception(self, msg, *args, **kwargs) -> None:
        self.buffered_logger.error(msg, *args, **kwargs, exc_info=True)


# ============================================================================
# Performance Logger - Логирование производительности
# ============================================================================

def get_ai_directory() -> str:
    """Определяет каталог для AI файлов (логи и модели)."""
    def is_frozen():
        return getattr(sys, 'frozen', False)
    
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
        # Пробуем импортировать Point если возможно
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
    """
    Класс для логирования производительности AI системы.
    
    Наследует функциональность AsyncLogger для асинхронного логирования
    и добавляет специфичные методы для метрик производительности.
    """

    def __init__(
        self, session_id: Optional[str] = None, enable_session_logging: bool = False
    ):
        # Асинхронное логирование
        self._async_logger = AsyncLogger()
        
        # Данные сессии
        self.session_id = session_id or self._generate_session_id()
        self.session_start_time = time.time()
        self.actions_log = []
        self.game_results = []
        self.enable_session_logging = enable_session_logging

        # Создаем директорию для логов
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
        from datetime import datetime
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
                "initial_bricks_count": len(game_state.remaining_bricks) if hasattr(game_state, 'remaining_bricks') else 0,
                "initial_ball_position": {
                    "x": game_state.ball_position.x if hasattr(game_state, 'ball_position') else 0,
                    "y": game_state.ball_position.y if hasattr(game_state, 'ball_position') else 0,
                },
            }
            self.log_action(start_data)
        except Exception:
            pass

    def log_game_end(self, game_state: Any, success: bool, final_score: int):
        """Логирует окончание игры."""
        try:
            bricks_remaining = 0 if success else (len(game_state.remaining_bricks) if hasattr(game_state, 'remaining_bricks') else 0)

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
        """
        Логирует позиции мяча и платформы.

        Args:
            ball_x: X координата центра мяча
            ball_y: Y координата центра мяча
            ball_vel_x: Скорость мяча по X
            ball_vel_y: Скорость мяча по Y
            paddle_x: X координата платформы
            paddle_y: Y координата платформы
            paddle_width: Ширина платформы
            paddle_height: Высота платформы
            reason: Причина логирования
        """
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
        """
        Логирует предсказание траектории мяча.

        Args:
            trajectory: Список точек предсказанной траектории
                       Каждая точка должна быть словарём с ключами 'x' и 'y'
        """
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
                json.dump(session_data, f, cls=CustomJSONEncoder, ensure_ascii=False, indent=2)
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
                json.dump(existing_results, f, cls=CustomJSONEncoder, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def stop(self) -> None:
        """Останавливает логирование."""
        self._async_logger.stop()

    def get_recent_actions(self, count: int = 10) -> List[Dict[str, Any]]:
        """
        Возвращает последние действия.

        Args:
            count: Количество последних действий для возврата

        Returns:
            Список последних действий
        """
        return self.actions_log[-count:] if self.actions_log else []


# ============================================================================
# Reaction Metrics - Метрики времени реакции
# ============================================================================

# Константы для сравнения с человеком
HUMAN_REACTION_TIME_MIN_MS = 150
HUMAN_REACTION_TIME_AVG_MS = 250
HUMAN_REACTION_TIME_MAX_MS = 400
DEFAULT_FPS = 60


@dataclass
class ReactionEvent:
    """Событие реакции платформы на мяч."""
    ball_entered_zone_time: float = 0.0
    paddle_movement_start_time: float = 0.0
    reaction_time_ms: float = 0.0
    ball_speed: int = 0
    ball_position: tuple = (0, 0)
    distance_to_target: float = 0.0
    time_to_intercept: float = 0.0
    successful_intercept: Optional[bool] = None  # None = неизвестно, True = перехвачено, False = потеряно
    frame_number: int = 0


@dataclass
class ReactionMetrics:
    """Агрегированные метрики реакции за игру."""
    total_events: int = 0
    events: List[ReactionEvent] = field(default_factory=list)
    avg_reaction_time_ms: float = 0.0
    min_reaction_time_ms: float = float('inf')
    max_reaction_time_ms: float = 0.0
    std_reaction_time_ms: float = 0.0
    avg_ball_speed: float = 0.0
    intercept_success_rate: float = 0.0
    avg_time_to_intercept: float = 0.0
    reaction_score: float = 0.0
    relative_performance: float = 0.0
    performance_grade: str = "N/A"


class ReactionTimeTracker:
    """Трекер времени реакции платформы."""

    def __init__(self, fps: int = DEFAULT_FPS):
        self._fps = fps
        self._frame_time = 1.0 / fps
        self._ball_in_separation_zone: bool = False
        self._ball_entered_zone_time: Optional[float] = None
        self._ball_entered_zone_frame: int = 0
        self._target_position_set: bool = False
        self._paddle_movement_started: bool = False
        self._last_ball_speed: int = 0
        self._last_ball_position: tuple = (0, 0)
        self._last_target_position: Optional[float] = None
        self._metrics = ReactionMetrics()
        self._current_event: Optional[ReactionEvent] = None

    def on_ball_enter_separation_zone(
        self,
        ball_speed: int,
        ball_position: tuple,
        frame_number: int = 0,
        separation_zone_top: int = 0,
        separation_zone_bottom: int = 0,
    ) -> None:
        """Обработка входа мяча в зону разделения."""
        print(f"[REACTION] on_ball_enter_separation_zone called: ball_speed={ball_speed}, ball_position={ball_position}, frame={frame_number}, _ball_in_sep_zone={self._ball_in_separation_zone}")
        # Use time.time() consistently (same as on_paddle_movement_start)
        current_time = time.time()
        if not self._ball_in_separation_zone:
            self._ball_in_separation_zone = True
            self._ball_entered_zone_time = current_time
            self._ball_entered_zone_frame = frame_number
            self._last_ball_speed = ball_speed
            self._last_ball_position = ball_position
            self._paddle_movement_started = False

            self._current_event = ReactionEvent(
                ball_entered_zone_time=current_time,
                ball_speed=ball_speed,
                ball_position=ball_position,
                frame_number=frame_number,
            )

    def on_target_position_set(
        self,
        target_x: float,
        paddle_x: float,
        ball_speed: int,
    ) -> None:
        """Обработка установки целевой позиции."""
        print(f"[REACTION] on_target_position_set called: target_x={target_x}, ball_speed={ball_speed}, _ball_in_sep_zone={self._ball_in_separation_zone}, _target_position_set={self._target_position_set}, _current_event={self._current_event}")
        if self._ball_in_separation_zone and not self._target_position_set:
            self._target_position_set = True
            self._last_target_position = target_x

            distance = abs(target_x - paddle_x)
            time_to_intercept = distance / max(ball_speed * 2, 1)

            if self._current_event:
                self._current_event.distance_to_target = distance
                self._current_event.time_to_intercept = time_to_intercept

    def on_paddle_movement_start(
        self,
        paddle_x: float,
        ball_speed: int,
        current_frame: int = 0,
    ) -> None:
        """Обработка начала движения платформы."""
        print(f"[REACTION] on_paddle_movement_start called: _ball_in_sep_zone={self._ball_in_separation_zone}, _target_position_set={self._target_position_set}, _paddle_movement_started={self._paddle_movement_started}, _current_event={self._current_event}")
        # Use time.time() consistently (same as on_ball_enter_separation_zone)
        movement_start_time = time.time()
        if self._ball_in_separation_zone and not self._paddle_movement_started:
            if self._ball_entered_zone_time is not None:
                reaction_time_ms = (movement_start_time - self._ball_entered_zone_time) * 1000
            else:
                reaction_time_ms = 0.0

            self._paddle_movement_started = True

            if self._current_event:
                self._current_event.paddle_movement_start_time = movement_start_time
                self._current_event.reaction_time_ms = reaction_time_ms

    def on_ball_intercepted(self, success: bool) -> None:
        """Обработка результата перехвата мяча."""
        print(f"[REACTION] on_ball_intercepted called: success={success}")
        print(f"[REACTION] _current_event before: {self._current_event}")
        print(f"[REACTION] _metrics.events count before: {len(self._metrics.events)}")
        
        # Ищем последнее событие со successful_intercept=None (неопределённое)
        updated = False
        for event in reversed(self._metrics.events):
            if event.successful_intercept is None:
                event.successful_intercept = success
                print(f"[REACTION] Updated existing event to {success}!")
                updated = True
                break
        
        if not updated:
            # Если нет событий с None, записываем новое
            if self._current_event:
                self._current_event.successful_intercept = success
                self._metrics.events.append(self._current_event)
                print(f"[REACTION] New event added! Total events now: {len(self._metrics.events)}")
                self._current_event = None
            else:
                print(f"[REACTION] No event to update or add!")
        
        self._reset_state()

    def on_ball_lost(self) -> None:
        """Обработка потери мяча - обновляем последнее событие с None до False."""
        print(f"[REACTION] on_ball_lost called")
        
        # Ищем последнее событие со successful_intercept=None (неопределённое)
        updated = False
        for event in reversed(self._metrics.events):
            if event.successful_intercept is None:
                event.successful_intercept = False
                print(f"[REACTION] Updated event to failed! Total events: {len(self._metrics.events)}")
                updated = True
                break
        
        if not updated:
            # Если нет событий с None, пробуем найти первое не-True
            for event in reversed(self._metrics.events):
                if event.successful_intercept is not True:
                    event.successful_intercept = False
                    print(f"[REACTION] Updated existing event to failed!")
                    updated = True
                    break
        
        if not updated:
            print("[REACTION] No event to update - ball lost without zone entry or all events already resolved")
        
        self._reset_state()

    def on_ball_bounce(self) -> None:
        """Обработка отскока мяча от платформы - обновляем последнее событие до True."""
        print("[REACTION] on_ball_bounce called - ball was intercepted!")
        print(f"[REACTION] _current_event: {self._current_event}")
        print(f"[REACTION] _metrics.events count: {len(self._metrics.events)}")
        
        # Ищем последнее событие со successful_intercept=None (неопределённое)
        updated = False
        for event in reversed(self._metrics.events):
            print(f"[REACTION] Checking event: successful_intercept={event.successful_intercept}")
            if event.successful_intercept is None:
                event.successful_intercept = True
                print(f"[REACTION] Updated event to successful! Total events: {len(self._metrics.events)}")
                updated = True
                break
        
        if not updated:
            # Если нет событий с None, возможно событие ещё не записано
            if self._current_event:
                self._current_event.successful_intercept = True
                if self._current_event not in self._metrics.events:
                    self._metrics.events.append(self._current_event)
                print(f"[REACTION] New event recorded as successful! Total events: {len(self._metrics.events)}")
                self._current_event = None
            else:
                print("[REACTION] No event to update - bounce happened without zone entry")
        
        self._reset_state()

    def _reset_state(self) -> None:
        """Сбрасывает состояние отслеживания."""
        self._ball_in_separation_zone = False
        self._ball_entered_zone_time = None
        self._target_position_set = False
        self._paddle_movement_started = False
        self._last_target_position = None

    def calculate_metrics(self) -> ReactionMetrics:
        """Вычисляет агрегированные метрики за игру."""
        events = self._metrics.events

        if not events:
            return self._metrics

        reaction_times = [e.reaction_time_ms for e in events if e.reaction_time_ms > 0]

        if reaction_times:
            self._metrics.total_events = len(events)
            self._metrics.avg_reaction_time_ms = statistics.mean(reaction_times)
            self._metrics.min_reaction_time_ms = min(reaction_times)
            self._metrics.max_reaction_time_ms = max(reaction_times)

            if len(reaction_times) > 1:
                self._metrics.std_reaction_time_ms = statistics.stdev(reaction_times)
            else:
                self._metrics.std_reaction_time_ms = 0.0
        else:
            self._metrics.total_events = len(events)
            self._metrics.avg_reaction_time_ms = 0.0
            self._metrics.min_reaction_time_ms = 0.0
            self._metrics.max_reaction_time_ms = 0.0
            self._metrics.std_reaction_time_ms = 0.0

        ball_speeds = [e.ball_speed for e in events]
        if ball_speeds:
            self._metrics.avg_ball_speed = statistics.mean(ball_speeds)

        successful = sum(1 for e in events if e.successful_intercept is True)
        # Считаем неудачные только если explicit True или False (не None)
        failed = sum(1 for e in events if e.successful_intercept is False)
        # Неопределённые события (None) не учитываем в расчёте
        defined_events = successful + failed
        if defined_events > 0:
            self._metrics.intercept_success_rate = successful / defined_events
        else:
            self._metrics.intercept_success_rate = 0.0

        time_to_intercept_list = [e.time_to_intercept for e in events if e.time_to_intercept > 0]
        if time_to_intercept_list:
            self._metrics.avg_time_to_intercept = statistics.mean(time_to_intercept_list)

        self._metrics.reaction_score = self._calculate_reaction_score()
        self._metrics.relative_performance = self._calculate_relative_performance()
        self._metrics.performance_grade = self._get_performance_grade()

        return self._metrics

    def _calculate_reaction_score(self) -> float:
        """Вычисляет комплексную оценку реакции (0-100)."""
        if not self._metrics.events:
            return 0.0

        # Фильтруем только определённые события (True или False)
        defined_events = [e for e in self._metrics.events if e.successful_intercept is not None]
        if not defined_events:
            return 0.0
        
        successful_count = sum(1 for e in defined_events if e.successful_intercept is True)
        failure_rate = 1.0 - (successful_count / len(defined_events))

        score = 100.0
        avg_reaction = self._metrics.avg_reaction_time_ms

        if avg_reaction > 0:
            speed_factor = max(1.0, self._metrics.avg_ball_speed / 10.0)
            ideal_reaction = HUMAN_REACTION_TIME_AVG_MS / speed_factor

            if avg_reaction > ideal_reaction:
                penalty = ((avg_reaction - ideal_reaction) / ideal_reaction) * 30
                score -= min(penalty, 30.0)

        score -= failure_rate * 40

        if self._metrics.std_reaction_time_ms > 50:
            variance_penalty = (self._metrics.std_reaction_time_ms - 50) / 50 * 10
            score -= min(variance_penalty, 10.0)

        return max(0.0, min(100.0, score))

    def _calculate_relative_performance(self) -> float:
        """Вычисляет относительную производительность."""
        if self._metrics.avg_reaction_time_ms <= 0:
            return 0.0

        relative = HUMAN_REACTION_TIME_AVG_MS / self._metrics.avg_reaction_time_ms
        return relative

    def _get_performance_grade(self) -> str:
        """Определяет оценку производительности."""
        score = self._metrics.reaction_score

        if score >= 90:
            return "Отлично"
        elif score >= 70:
            return "Хорошо"
        elif score >= 50:
            return "Удовлетворительно"
        else:
            return "Плохо"

    def get_metrics(self) -> ReactionMetrics:
        """Возвращает текущие метрики."""
        return self._metrics

    def reset(self) -> None:
        """Сбрасывает все метрики."""
        self._metrics = ReactionMetrics()
        self._current_event = None
        self._reset_state()

    def print_summary(self) -> None:
        """Выводит сводку метрик в консоль."""
        metrics = self.calculate_metrics()
        print("=== Reaction Time Summary ===")
        print(f"Total Events: {metrics.total_events}")
        print(f"Avg Reaction Time: {metrics.avg_reaction_time_ms:.2f} ms")
        print(f"Min Reaction Time: {metrics.min_reaction_time_ms:.2f} ms")
        print(f"Max Reaction Time: {metrics.max_reaction_time_ms:.2f} ms")
        print(f"Intercept Success Rate: {metrics.intercept_success_rate * 100:.1f}%")
        print(f"Reaction Score: {metrics.reaction_score:.1f}")
        print(f"Performance Grade: {metrics.performance_grade}")
        print("=" * 30)
    
    def save_to_json(self, filepath: str = None) -> str:
        """
        Сохраняет метрики в JSON файл.
        
        Args:
            filepath: Путь к файлу. Если None, создаётся автоматически.
            
        Returns:
            Путь к сохранённому файлу.
        """
        import os
        from datetime import datetime
        
        metrics = self.calculate_metrics()
        
        # Создаём директорию если не существует
        if filepath is None:
            # Используем корневую директорию проекта
            # Поднимаемся из utils/ на уровень проекта
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            logs_dir = os.path.join(base_dir, "game", "logs", "reaction_metrics")
            os.makedirs(logs_dir, exist_ok=True)
            
            # Формат: reaction_2026-03-18_02-41-24.json
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            filepath = os.path.join(logs_dir, f"reaction_{timestamp}.json")
        else:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        # Подготавливаем данные для JSON
        data = {
            "session_info": {
                "timestamp": datetime.now().isoformat(),
                "total_events": metrics.total_events,
            },
            "reaction_times": {
                "avg_ms": round(metrics.avg_reaction_time_ms, 3),
                "min_ms": round(metrics.min_reaction_time_ms, 3),
                "max_ms": round(metrics.max_reaction_time_ms, 3),
                "std_ms": round(metrics.std_reaction_time_ms, 3),
            },
            "intercept": {
                "success_rate": round(metrics.intercept_success_rate, 3),
            },
            "ball_speed": {
                "avg": round(metrics.avg_ball_speed, 3),
            },
            "time_to_intercept": {
                "avg": round(metrics.avg_time_to_intercept, 3),
            },
            "score": {
                "reaction_score": round(metrics.reaction_score, 3),
                "relative_performance": round(metrics.relative_performance, 3),
                "grade": metrics.performance_grade,
            },
            "events": []
        }
        
        # Добавляем детали каждого события
        for event in metrics.events:
            data["events"].append({
                "frame_number": event.frame_number,
                "ball_position": event.ball_position,
                "ball_speed": event.ball_speed,
                "reaction_time_ms": round(event.reaction_time_ms, 3),
                "distance_to_target": round(event.distance_to_target, 3),
                "time_to_intercept": round(event.time_to_intercept, 3),
                "successful_intercept": event.successful_intercept,
            })
        
        # Сохраняем в файл
        try:
            import json
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"Reaction metrics saved to: {filepath}")
        except Exception as e:
            print(f"[REACTION ERROR] Failed to save metrics: {e}")
        return filepath

    def get_all_metrics_files(self) -> list:
        """Возвращает список всех файлов с метриками."""
        import os
        from datetime import datetime
        
        # Используем корневую директорию проекта
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        logs_dir = os.path.join(base_dir, "game", "logs", "reaction_metrics")
        
        if not os.path.exists(logs_dir):
            return []
        
        files = []
        for f in os.listdir(logs_dir):
            if f.startswith("reaction_") and f.endswith(".json"):
                files.append(os.path.join(logs_dir, f))
        
        return sorted(files)

    def print_total_summary(self) -> None:
        """Выводит суммарную статистику по всем файлам метрик."""
        import json
        import statistics
        
        files = self.get_all_metrics_files()
        
        if not files:
            print("=== No reaction metrics files found ===")
            return
        
        print("\n" + "=" * 50)
        print("=== TOTAL REACTION METRICS SUMMARY ===")
        print(f"Total sessions: {len(files)}")
        
        all_reaction_times = []
        all_success_rates = []
        all_scores = []
        all_total_events = []
        
        for filepath in files:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                    if data.get('reaction_times', {}).get('avg_ms', 0) > 0:
                        all_reaction_times.append(data['reaction_times']['avg_ms'])
                    all_success_rates.append(data['intercept']['success_rate'])
                    all_scores.append(data['score']['reaction_score'])
                    all_total_events.append(data['session_info']['total_events'])
            except Exception as e:
                print(f"Error reading {filepath}: {e}")
        
        if all_reaction_times:
            print(f"\nReaction Time:")
            print(f"  Avg: {statistics.mean(all_reaction_times):.2f} ms")
            print(f"  Min: {min(all_reaction_times):.2f} ms")
            print(f"  Max: {max(all_reaction_times):.2f} ms")
        
        if all_success_rates:
            print(f"\nIntercept Success Rate:")
            print(f"  Avg: {statistics.mean(all_success_rates) * 100:.1f}%")
        
        if all_scores:
            print(f"\nReaction Score:")
            print(f"  Avg: {statistics.mean(all_scores):.1f}")
        
        if all_total_events:
            print(f"\nTotal Events Across All Sessions: {sum(all_total_events)}")
        
        print("=" * 50 + "\n")


# ============================================================================
# Performance Metrics - Метрики производительности платформы
# ============================================================================

def calculate_performance_score(
    reaction_time_ms: float,
    ball_speed: int,
    intercept_success: bool,
    human_avg_reaction_ms: float = 250.0,
) -> float:
    """Вычисляет оценку производительности."""
    score = 100.0

    if reaction_time_ms > 0:
        speed_factor = max(1.0, ball_speed / 10.0)
        ideal_reaction = human_avg_reaction_ms / speed_factor

        if reaction_time_ms > ideal_reaction:
            penalty = ((reaction_time_ms - ideal_reaction) / ideal_reaction) * 30
            score -= min(penalty, 30.0)

    if not intercept_success:
        score -= 40

    return max(0.0, min(100.0, score))


def get_performance_grade(score: float) -> str:
    """Определяет оценку производительности по числовому показателю."""
    if score >= 90:
        return "Отлично"
    elif score >= 70:
        return "Хорошо"
    elif score >= 50:
        return "Удовлетворительно"
    else:
        return "Плохо"


def compare_to_human(reaction_time_ms: float) -> dict:
    """Сравнивает время реакции с эталонными значениями человека."""
    human_min = 150
    human_avg = 250
    human_max = 400

    relative_to_avg = human_avg / reaction_time_ms if reaction_time_ms > 0 else 0

    if reaction_time_ms <= human_min:
        category = "спортсмен"
    elif reaction_time_ms <= human_avg:
        category = "средний человек"
    elif reaction_time_ms <= human_max:
        category = "медленный человек"
    else:
        category = "медленнее человека"

    return {
        "reaction_time_ms": reaction_time_ms,
        "relative_performance": relative_to_avg,
        "category": category,
        "human_min_ms": human_min,
        "human_avg_ms": human_avg,
        "human_max_ms": human_max,
    }


class PerformanceAnalyzer:
    """Анализатор производительности платформы."""

    def __init__(self):
        self._games_scores: list = []
        self._games_reaction_times: list = []

    def add_game_data(
        self,
        avg_reaction_time_ms: float,
        intercept_success_rate: float,
        reaction_score: float,
    ) -> None:
        """Добавляет данные игры для анализа."""
        self._games_scores.append(reaction_score)
        self._games_reaction_times.append(avg_reaction_time_ms)

    def get_average_score(self) -> float:
        """Возвращает среднюю оценку за все игры."""
        if not self._games_scores:
            return 0.0
        return sum(self._games_scores) / len(self._games_scores)

    def get_average_reaction_time(self) -> float:
        """Возвращает среднее время реакции за все игры."""
        if not self._games_reaction_times:
            return 0.0
        return sum(self._games_reaction_times) / len(self._games_reaction_times)

    def get_trend(self) -> str:
        """Определяет тренд производительности."""
        if len(self._games_scores) < 2:
            return "stable"

        recent = self._games_scores[-1]
        previous = self._games_scores[-2]
        difference = recent - previous

        if difference > 5:
            return "improving"
        elif difference < -5:
            return "declining"
        else:
            return "stable"

    def reset(self) -> None:
        """Сбрасывает все накопленные данные."""
        self._games_scores.clear()
        self._games_reaction_times.clear()


# ============================================================================
# Фабричные функции для обратной совместимости
# ============================================================================

def create_reaction_time_tracker(fps: int = DEFAULT_FPS) -> ReactionTimeTracker:
    """Фабричная функция для создания трекера времени реакции."""
    return ReactionTimeTracker(fps=fps)


# ============================================================================
# Экспорт всех классов и функций
# ============================================================================

__all__ = [
    # Async Logger
    "AsyncLogger",
    # Buffered Logger
    "BufferedLogger",
    "BufferedLoggerAdapter",
    # Performance Logger
    "PerformanceLogger",
    "get_ai_directory",
    "CustomJSONEncoder",
    # Reaction Metrics
    "ReactionEvent",
    "ReactionMetrics",
    "ReactionTimeTracker",
    "create_reaction_time_tracker",
    "set_tracker_reference",
    "HUMAN_REACTION_TIME_MIN_MS",
    "HUMAN_REACTION_TIME_AVG_MS",
    "HUMAN_REACTION_TIME_MAX_MS",
    "DEFAULT_FPS",
    # Performance Metrics
    "PerformanceAnalyzer",
    "calculate_performance_score",
    "get_performance_grade",
    "compare_to_human",
]
