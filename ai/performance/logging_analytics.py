"""
Модуль аналитики и отчетности производительности AI системы
Содержит методы для анализа данных и генерации отчетов
"""

import json
import os
import time
from typing import Any, Dict, List

# Импорт зависимостей из родительской директории
from ..platform_utils import is_frozen
from .logging_core import get_ai_directory


class PerformanceAnalytics:
    """
    Класс для аналитики и отчетности производительности.
    Содержит методы для анализа данных логирования и генерации отчетов.
    """

    def __init__(self, logger_instance=None):
        """
        Инициализирует аналитику.

        Args:
            logger_instance: Опциональный экземпляр PerformanceLogger для доступа к данным
        """
        self.logger = logger_instance
        # Используем данные из logger если передан
        if logger_instance:
            self.session_id = logger_instance.session_id
            self.session_start_time = logger_instance.session_start_time
            self.actions_log = logger_instance.actions_log
            self.game_results = logger_instance.game_results
            self.logs_dir = logger_instance.logs_dir
        else:
            self.session_id = None
            self.session_start_time = None
            self.actions_log = []
            self.game_results = []
            # Получаем директорию логов
            ai_dir = get_ai_directory()
            self.logs_dir = os.path.join(ai_dir, "logs")

    def finalize_and_analyze(self):
        """
        Финальная обработка логов при выходе из программы:
        1. Сохраняет финальный лог сессии
        2. Запускает анализатор логов
        3. Сохраняет результат анализа
        4. Удаляет старые session логи (оставляет только последний, если нужен)
        5. Удаляет файлы после обработки
        """
        if not self.logger or not self.logger.enable_session_logging:
            return

        # Сохраняем финальный лог сессии
        self.logger.save_session_log()

        # Запускаем анализатор логов
        try:
# from ..log_analyzer import LogAnalyzer  # type: ignore[reportMissingImports]

            analyzer = LogAnalyzer()
            analyzer.load_logs(self.logs_dir)
            analysis_result = analyzer.analyze_movement_patterns()

            # Сохраняем результат анализа
            analysis_file = os.path.join(
                self.logs_dir, f"analysis_{self.session_id}.json"
            )
            try:
                with open(analysis_file, "w", encoding="utf-8") as f:
                    json.dump(analysis_result, f, ensure_ascii=False, indent=2)
            except (OSError, IOError, TypeError) as e:
                if not is_frozen():
                    print(f"[LOG] Ошибка сохранения анализа: {e}")

            # КРИТИЧНО: Удаляем старые session логи, оставляя только последний (самый новый)
            try:
                session_files = []
                for file in os.listdir(self.logs_dir):
                    if file.startswith("session_") and file.endswith(".json"):
                        file_path = os.path.join(self.logs_dir, file)
                        try:
                            # Получаем время модификации файла
                            mtime = os.path.getmtime(file_path)
                            session_files.append((mtime, file_path))
                        except Exception:
                            # Если не удается получить время, добавляем с минимальным временем
                            session_files.append((0, file_path))

                # Сортируем по времени модификации (самый новый последний)
                session_files.sort(key=lambda x: x[0])

                # Удаляем все session файлы, кроме последнего (самого нового)
                if len(session_files) > 1:
                    # Удаляем все кроме последнего
                    for mtime, file_path in session_files[:-1]:
                        try:
                            os.remove(file_path)
                            if not is_frozen():
                                print(
                                    f"[LOG] Удален старый session лог: {os.path.basename(file_path)}"
                                )
                        except Exception as e:
                            if not is_frozen():
                                print(
                                    f"[LOG] Не удалось удалить лог {file_path}: {e}"
                                )

                # КРИТИЧНО: После обработки удаляем все session файлы (включая последний)
                # Они больше не нужны, так как анализ уже выполнен
                for mtime, file_path in session_files:
                    try:
                        if os.path.exists(file_path):
                            os.remove(file_path)
                            if not is_frozen():
                                print(
                                    f"[LOG] Удален session лог после обработки: {os.path.basename(file_path)}"
                                )
                    except Exception as e:
                        if not is_frozen():
                            print(
                                f"[LOG] Не удалось удалить лог {file_path}: {e}"
                            )
            except Exception as e:
                if not is_frozen():
                    print(f"[LOG] Ошибка при очистке session логов: {e}")

            # КРИТИЧНО: Удаляем старые analysis файлы, оставляя только последний (самый новый)
            try:
                analysis_files = []
                for file in os.listdir(self.logs_dir):
                    if file.startswith("analysis_") and file.endswith(".json"):
                        file_path = os.path.join(self.logs_dir, file)
                        try:
                            mtime = os.path.getmtime(file_path)
                            analysis_files.append((mtime, file_path))
                        except Exception:
                            analysis_files.append((0, file_path))

                # Сортируем по времени модификации (самый новый последний)
                analysis_files.sort(key=lambda x: x[0])

                # Удаляем все analysis файлы, кроме последнего (самого нового)
                if len(analysis_files) > 1:
                    for mtime, file_path in analysis_files[:-1]:
                        try:
                            os.remove(file_path)
                            if not is_frozen():
                                print(
                                    f"[LOG] Удален старый analysis файл: {os.path.basename(file_path)}"
                                )
                        except Exception as e:
                            if not is_frozen():
                                print(
                                    f"[LOG] Не удалось удалить analysis файл {file_path}: {e}"
                                )
            except Exception as e:
                if not is_frozen():
                    print(f"[LOG] Ошибка при очистке analysis файлов: {e}")

        except Exception as e:
            if not is_frozen():
                print(f"[LOG] Ошибка при анализе логов: {e}")

    def generate_performance_report(self) -> Dict[str, Any]:
        """Генерирует отчет о производительности"""
        if not self.actions_log:
            return {"error": "Нет данных для анализа"}

        report = {
            "session_info": {
                "session_id": self.session_id,
                "duration": (
                    time.time() - self.session_start_time
                    if self.session_start_time
                    else 0
                ),
                "total_actions": len(self.actions_log),
            },
            "game_performance": {},
            "paddle_movements": {},
            "prediction_accuracy": {},
            "learning_progress": {},
        }

        # Анализ производительности игры
        game_actions = [
            a for a in self.actions_log if a.get("type") == "game_end"
        ]
        if game_actions:
            successful_games = [
                g for g in game_actions if g.get("success", False)
            ]
            report["game_performance"] = {
                "total_games": len(game_actions),
                "successful_games": len(successful_games),
                "success_rate": (
                    len(successful_games) / len(game_actions)
                    if game_actions
                    else 0
                ),
                "average_score": sum(
                    g.get("final_score", 0) for g in game_actions
                )
                / len(game_actions),
                "average_duration": sum(
                    g.get("game_duration", 0) for g in game_actions
                )
                / len(game_actions),
            }

        # Анализ движений платформы
        movement_actions = [
            a for a in self.actions_log if a.get("type") == "paddle_movement"
        ]
        if movement_actions:
            total_distance = sum(
                a.get("movement_distance", 0) for a in movement_actions
            )
            report["paddle_movements"] = {
                "total_movements": len(movement_actions),
                "total_distance": total_distance,
                "average_distance": (
                    total_distance / len(movement_actions)
                    if movement_actions
                    else 0
                ),
            }

        # Анализ точности предсказаний
        interaction_actions = [
            a for a in self.actions_log if a.get("type") == "brick_interaction"
        ]
        if interaction_actions:
            accuracies = [
                a.get("prediction_accuracy", 0)
                for a in interaction_actions
                if a.get("prediction_accuracy") is not None
            ]
            if accuracies:
                report["prediction_accuracy"] = {
                    "total_predictions": len(accuracies),
                    "average_accuracy": sum(accuracies) / len(accuracies),
                    "best_accuracy": max(accuracies),
                    "worst_accuracy": min(accuracies),
                }

        return report

    def get_recent_actions(self, count: int = 10) -> List[Dict[str, Any]]:
        """Возвращает последние действия"""
        return self.actions_log[-count:] if self.actions_log else []

    def analyze_trends(self) -> Dict[str, Any]:
        """Анализирует тренды в производительности"""
        if len(self.actions_log) < 10:
            return {"error": "Недостаточно данных для анализа трендов"}

        trends = {
            "performance_trend": "stable",
            "accuracy_trend": "stable",
            "efficiency_trend": "stable",
        }

        # Простой анализ трендов на основе последних действий
        recent_actions = self.actions_log[-20:]  # Последние 20 действий

        # Анализ успешности действий
        successful_actions = [
            a for a in recent_actions if a.get("success", False)
        ]
        if len(successful_actions) > 15:
            trends["performance_trend"] = "improving"
        elif len(successful_actions) < 5:
            trends["performance_trend"] = "declining"

        return trends

    def clear_session_data(self):
        """Очищает данные текущей сессии"""
        self.actions_log = []
        self.game_results = []
        self.session_start_time = time.time()


def generate_performance_report_static(
    actions_log: List[Dict],
    session_id: str = None,
    session_start_time: float = None,
) -> Dict[str, Any]:
    """
    Статическая функция для генерации отчета о производительности.
    Используется без создания экземпляра класса.

    Args:
        actions_log: Список действий для анализа
        session_id: ID сессии
        session_start_time: Время начала сессии

    Returns:
        Словарь с отчетом о производительности
    """
    if not actions_log:
        return {"error": "Нет данных для анализа"}

    report = {
        "session_info": {
            "session_id": session_id,
            "duration": (
                time.time() - session_start_time if session_start_time else 0
            ),
            "total_actions": len(actions_log),
        },
        "game_performance": {},
        "paddle_movements": {},
        "prediction_accuracy": {},
    }

    # Анализ производительности игры
    game_actions = [a for a in actions_log if a.get("type") == "game_end"]
    if game_actions:
        successful_games = [g for g in game_actions if g.get("success", False)]
        report["game_performance"] = {
            "total_games": len(game_actions),
            "successful_games": len(successful_games),
            "success_rate": (
                len(successful_games) / len(game_actions)
                if game_actions
                else 0
            ),
            "average_score": sum(g.get("final_score", 0) for g in game_actions)
            / len(game_actions),
            "average_duration": sum(
                g.get("game_duration", 0) for g in game_actions
            )
            / len(game_actions),
        }

    # Анализ движений платформы
    movement_actions = [
        a for a in actions_log if a.get("type") == "paddle_movement"
    ]
    if movement_actions:
        total_distance = sum(
            a.get("movement_distance", 0) for a in movement_actions
        )
        report["paddle_movements"] = {
            "total_movements": len(movement_actions),
            "total_distance": total_distance,
            "average_distance": (
                total_distance / len(movement_actions)
                if movement_actions
                else 0
            ),
        }

    # Анализ точности предсказаний
    interaction_actions = [
        a for a in actions_log if a.get("type") == "brick_interaction"
    ]
    if interaction_actions:
        accuracies = [
            a.get("prediction_accuracy", 0)
            for a in interaction_actions
            if a.get("prediction_accuracy") is not None
        ]
        if accuracies:
            report["prediction_accuracy"] = {
                "total_predictions": len(accuracies),
                "average_accuracy": sum(accuracies) / len(accuracies),
                "best_accuracy": max(accuracies),
                "worst_accuracy": min(accuracies),
            }

    return report


def analyze_trends_static(actions_log: List[Dict]) -> Dict[str, Any]:
    """
    Статическая функция для анализа трендов производительности.

    Args:
        actions_log: Список действий для анализа

    Returns:
        Словарь с трендами
    """
    if len(actions_log) < 10:
        return {"error": "Недостаточно данных для анализа трендов"}

    trends = {
        "performance_trend": "stable",
        "accuracy_trend": "stable",
        "efficiency_trend": "stable",
    }

    # Простой анализ трендов на основе последних действий
    recent_actions = actions_log[-20:]  # Последние 20 действий

    # Анализ успешности действий
    successful_actions = [a for a in recent_actions if a.get("success", False)]
    if len(successful_actions) > 15:
        trends["performance_trend"] = "improving"
    elif len(successful_actions) < 5:
        trends["performance_trend"] = "declining"

    return trends
