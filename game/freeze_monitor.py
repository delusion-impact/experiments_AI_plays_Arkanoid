# -*- coding: utf-8 -*-
"""Мониторинг зависаний game loop"""

import threading
import time
from typing import Any, Dict, Optional


class FreezeMonitor:
    """Мониторинг зависаний game loop"""

    def __init__(
        self,
        logger: Any,
        freeze_threshold_ms: float = 100.0,
        critical_threshold_ms: float = 500.0,
    ) -> None:
        self.logger = logger
        self.freeze_threshold_ms = freeze_threshold_ms
        self.critical_threshold_ms = critical_threshold_ms
        self._last_frame_time: Optional[float] = None
        self._frame_times: list = []
        self._max_frame_times = 60
        self._freeze_count = 0
        self._critical_freeze_count = 0
        self._lock = threading.Lock()

    def check_frame_time(self, frame_num: int) -> Dict[str, Any]:
        """Проверяет время кадра и возвращает статус"""
        current_time = time.perf_counter()

        if self._last_frame_time is None:
            self._last_frame_time = current_time
            return {
                "elapsed_ms": 0.0,
                "is_freeze": False,
                "is_critical": False,
            }

        elapsed_ms = (current_time - self._last_frame_time) * 1000.0

        result = {
            "elapsed_ms": elapsed_ms,
            "is_freeze": False,
            "is_critical": False,
        }

        with self._lock:
            self._frame_times.append(elapsed_ms)
            if len(self._frame_times) > self._max_frame_times:
                self._frame_times.pop(0)

            if elapsed_ms >= self.critical_threshold_ms:
                self._critical_freeze_count += 1
                result["is_critical"] = True
                result["is_freeze"] = True
                self.logger.warning(
                    f"[FREEZE] КРИТИЧЕСКОЕ ЗАВИСАНИЕ! Кадр {frame_num}, "
                    f"время: {elapsed_ms:.1f}ms (порог: "
                    f"{self.critical_threshold_ms}ms)"
                )
            elif elapsed_ms >= self.freeze_threshold_ms:
                self._freeze_count += 1
                result["is_freeze"] = True
                self.logger.warning(
                    f"[FREEZE] Зависание! Кадр {frame_num}, "
                    f"время: {elapsed_ms:.1f}ms (порог: "
                    f"{self.freeze_threshold_ms}ms)"
                )

            self._last_frame_time = current_time

        return result

    def get_stats(self) -> Dict[str, Any]:
        """Возвращает статистику"""
        with self._lock:
            avg_time = (
                sum(self._frame_times) / len(self._frame_times)
                if self._frame_times
                else 0
            )
            max_time = max(self._frame_times) if self._frame_times else 0
            return {
                "avg_frame_time_ms": avg_time,
                "max_frame_time_ms": max_time,
                "freeze_count": self._freeze_count,
                "critical_freeze_count": self._critical_freeze_count,
                "total_frames": len(self._frame_times),
            }


def log_freeze_stats(
    frame_counter: int,
    freeze_monitor: FreezeMonitor,
    logger: Any,
) -> None:
    """Логирование статистики зависаний каждые 60 кадров"""
    if frame_counter % 60 == 0:
        freeze_status = freeze_monitor.check_frame_time(frame_counter)
        if freeze_status["is_freeze"]:
            stats = freeze_monitor.get_stats()
            logger.info(
                f"[FREEZE_STATS] Avg: {stats['avg_frame_time_ms']:.1f}ms, "
                f"Max: {stats['max_frame_time_ms']:.1f}ms, "
                f"Freezes: {stats['freeze_count']}, "
                f"Critical: {stats['critical_freeze_count']}"
            )
