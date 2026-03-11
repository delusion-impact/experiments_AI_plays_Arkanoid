"""
Модуль для логирования производительности AI системы
Этот файл служит фасадом для обратной совместимости.
Основная функциональность перенесена в ai/performance/
"""

# Реэкспорт из новой структуры модулей
from ai.performance.logging_core import (
    PerformanceLogger,
    get_ai_directory,
    CustomJSONEncoder,
)

from ai.performance.logging_analytics import (
    PerformanceAnalytics,
    generate_performance_report_static,
    analyze_trends_static,
)

# Для обратной совместимости добавляем методы аналитики в PerformanceLogger
# через наследование или делегирование

# Расширяем класс PerformanceLogger методами аналитики
_original_init = PerformanceLogger.__init__
_original_generate_report = None
_original_analyze_trends = None
_original_get_recent = None
_original_clear = None
_original_del = None


def _extended_init(self, session_id=None, enable_session_logging=False):
    """Расширенный инициализатор с аналитикой"""
    _original_init(self, session_id, enable_session_logging)
    # Добавляем аналитику
    self._analytics = PerformanceAnalytics(self)


def _extended_generate_report(self):
    """Генерирует отчет о производительности"""
    return self._analytics.generate_performance_report()


def _extended_analyze_trends(self):
    """Анализирует тренды в производительности"""
    return self._analytics.analyze_trends()


def _extended_get_recent_actions(self, count=10):
    """Возвращает последние действия"""
    return self._analytics.get_recent_actions(count)


def _extended_clear_session_data(self):
    """Очищает данные текущей сессии"""
    self._analytics.clear_session_data()


def _extended_finalize_and_analyze(self):
    """Финальная обработка логов при выходе из программы"""
    self._analytics.finalize_and_analyze()


def _extended_test_json_serialization(self):
    """Тестирует JSON сериализацию различных объектов"""
    from .game_state import Point
    import pygame
    import json

    # Создаем тестовые данные
    test_point = Point(100, 200)
    test_rect = pygame.Rect(50, 50, 100, 30)
    test_data = {
        "point": test_point,
        "rect": test_rect,
        "string": "test string",
        "number": 42,
        "list": [1, 2, 3],
    }

    try:
        # Тестируем сериализацию
        json_str = json.dumps(
            test_data, cls=CustomJSONEncoder, ensure_ascii=False, indent=2
        )
        print("JSON Serialization Test:")
        print(json_str)

        # Тестируем десериализацию
        parsed_data = json.loads(json_str)
        print("\nDeserialized data:")
        print(parsed_data)

        return True
    except Exception as e:
        print(f"Error in JSON serialization test: {e}")
        return False


# Применяем расширения
PerformanceLogger.__init__ = _extended_init
PerformanceLogger.generate_performance_report = _extended_generate_report
PerformanceLogger.analyze_trends = _extended_analyze_trends
PerformanceLogger.get_recent_actions = _extended_get_recent_actions
PerformanceLogger.clear_session_data = _extended_clear_session_data
PerformanceLogger.finalize_and_analyze = _extended_finalize_and_analyze
PerformanceLogger.test_json_serialization = _extended_test_json_serialization

__all__ = [
    "PerformanceLogger",
    "get_ai_directory",
    "CustomJSONEncoder",
    "PerformanceAnalytics",
    "generate_performance_report_static",
    "analyze_trends_static",
]
