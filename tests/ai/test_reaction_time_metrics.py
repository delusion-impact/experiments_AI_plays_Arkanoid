"""
Тесты для модуля reaction_time_metrics.

Проверяет корректность работы трекера времени реакции платформы.
"""

import time
import pytest
from ai.reaction_time_metrics import (
    ReactionTimeTracker,
    ReactionEvent,
    ReactionMetrics,
    HUMAN_REACTION_TIME_MIN_MS,
    HUMAN_REACTION_TIME_AVG_MS,
    HUMAN_REACTION_TIME_MAX_MS,
    DEFAULT_FPS,
)


class TestReactionTimeTracker:
    """Тесты для класса ReactionTimeTracker."""
    
    def test_create_tracker(self):
        """Тест создания трекера."""
        tracker = ReactionTimeTracker(fps=60)
        assert tracker is not None
        assert tracker._fps == 60
    
    def test_ball_enter_separation_zone(self):
        """Тест входа мяча в зону разделения."""
        tracker = ReactionTimeTracker()
        
        tracker.on_ball_enter_separation_zone(
            ball_speed=10,
            ball_position=(100, 200),
            frame_number=100,
        )
        
        assert tracker._ball_in_separation_zone is True
        assert tracker._ball_entered_zone_time is not None
        assert tracker._current_event is not None
        assert tracker._current_event.ball_speed == 10
    
    def test_target_position_set(self):
        """Тест установки целевой позиции."""
        tracker = ReactionTimeTracker()
        
        # Мяч входит в зону
        tracker.on_ball_enter_separation_zone(ball_speed=10, ball_position=(100, 200))
        
        # Устанавливаем целевую позицию
        tracker.on_target_position_set(
            target_x=300,
            paddle_x=200,
            ball_speed=10,
        )
        
        assert tracker._target_position_set is True
        assert tracker._current_event.distance_to_target == 100
    
    def test_paddle_movement_start(self):
        """Тест начала движения платформы."""
        # Инициализируем pygame для работы с time.get_ticks()
        import pygame
        pygame.init()
        
        tracker = ReactionTimeTracker()
        
        # Мяч входит в зону
        tracker.on_ball_enter_separation_zone(ball_speed=10, ball_position=(100, 200))
        
        # Немного ждем (имитация времени реакции)
        time.sleep(0.05)  # 50 мс
        
        # Платформа начинает движение
        tracker.on_paddle_movement_start(paddle_x=200, ball_speed=10)
        
        assert tracker._paddle_movement_started is True
        assert tracker._current_event.reaction_time_ms >= 40  # >= 40ms с учетом погрешности
    
    def test_successful_intercept(self):
        """Тест успешного перехвата мяча."""
        tracker = ReactionTimeTracker()
        
        # Симулируем полный цикл реакции
        tracker.on_ball_enter_separation_zone(ball_speed=10, ball_position=(100, 200))
        time.sleep(0.05)
        tracker.on_paddle_movement_start(paddle_x=200, ball_speed=10)
        
        # Перехват мяча
        tracker.on_ball_intercepted(success=True)
        
        assert len(tracker._metrics.events) == 1
        assert tracker._metrics.events[0].successful_intercept is True
    
    def test_ball_lost(self):
        """Тест потери мяча."""
        tracker = ReactionTimeTracker()
        
        # Симулируем полный цикл реакции
        tracker.on_ball_enter_separation_zone(ball_speed=10, ball_position=(100, 200))
        time.sleep(0.05)
        tracker.on_paddle_movement_start(paddle_x=200, ball_speed=10)
        
        # Мяч потерян
        tracker.on_ball_lost()
        
        assert len(tracker._metrics.events) == 1
        assert tracker._metrics.events[0].successful_intercept is False
    
    def test_reset(self):
        """Тест сброса трекера."""
        tracker = ReactionTimeTracker()
        
        # Добавляем данные
        tracker.on_ball_enter_separation_zone(ball_speed=10, ball_position=(100, 200))
        tracker.on_ball_intercepted(success=True)
        
        # Сбрасываем
        tracker.reset()
        
        assert len(tracker._metrics.events) == 0
        assert tracker._current_event is None
        assert tracker._ball_in_separation_zone is False


class TestReactionMetrics:
    """Тесты для вычисления метрик."""
    
    def test_calculate_metrics_empty(self):
        """Тест вычисления метрик без данных."""
        tracker = ReactionTimeTracker()
        metrics = tracker.calculate_metrics()
        
        assert metrics.total_events == 0
    
    def test_calculate_metrics_with_data(self):
        """Тест вычисления метрик с данными."""
        import pygame
        pygame.init()
        
        tracker = ReactionTimeTracker()
        
        # Добавляем несколько событий
        for i in range(5):
            tracker.on_ball_enter_separation_zone(
                ball_speed=10 + i,
                ball_position=(100 + i * 10, 200),
                frame_number=i,
            )
            time.sleep(0.05)
            tracker.on_paddle_movement_start(
                paddle_x=200 + i * 10,
                ball_speed=10 + i,
            )
            tracker.on_ball_intercepted(success=(i % 2 == 0))  # 2 успешных, 3 неуспешных
        
        metrics = tracker.calculate_metrics()
        
        assert metrics.total_events == 5
        assert metrics.avg_reaction_time_ms > 0
        assert metrics.intercept_success_rate == 0.6  # 3/5
    
    def test_reaction_score(self):
        """Тест вычисления оценки реакции."""
        tracker = ReactionTimeTracker()
        
        # Добавляем события с быстрой реакцией и высокой успешностью
        for i in range(10):
            tracker.on_ball_enter_separation_zone(ball_speed=15, ball_position=(100, 200))
            time.sleep(0.02)  # 20ms - быстрая реакция
            tracker.on_paddle_movement_start(paddle_x=200, ball_speed=15)
            tracker.on_ball_intercepted(success=True)
        
        metrics = tracker.calculate_metrics()
        
        # Оценка должна быть высокой при быстрой реакции
        assert metrics.reaction_score > 50
    
    def test_relative_performance(self):
        """Тест вычисления относительной производительности."""
        import pygame
        pygame.init()
        
        tracker = ReactionTimeTracker()
        
        # Добавляем событие со средним временем реакции
        tracker.on_ball_enter_separation_zone(ball_speed=10, ball_position=(100, 200))
        time.sleep(0.25)  # 250ms - среднее время реакции человека
        tracker.on_paddle_movement_start(paddle_x=200, ball_speed=10)
        tracker.on_ball_intercepted(success=True)
        
        metrics = tracker.calculate_metrics()
        
        # Относительная производительность должна быть около 1.0
        assert 0.9 <= metrics.relative_performance <= 1.1
    
    def test_performance_grade(self):
        """Тест определения оценки производительности."""
        tracker = ReactionTimeTracker()
        
        # Высокая оценка
        for i in range(10):
            tracker.on_ball_enter_separation_zone(ball_speed=15, ball_position=(100, 200))
            time.sleep(0.015)  # Очень быстрая реакция
            tracker.on_paddle_movement_start(paddle_x=200, ball_speed=15)
            tracker.on_ball_intercepted(success=True)
        
        metrics = tracker.calculate_metrics()
        
        assert metrics.performance_grade in ["Отлично", "Хорошо", "Удовлетворительно", "Плохо", "N/A"]


class TestConstants:
    """Тесты констант."""
    
    def test_human_reaction_times(self):
        """Тест констант времени реакции человека."""
        assert HUMAN_REACTION_TIME_MIN_MS == 150
        assert HUMAN_REACTION_TIME_AVG_MS == 250
        assert HUMAN_REACTION_TIME_MAX_MS == 400
        assert HUMAN_REACTION_TIME_MIN_MS < HUMAN_REACTION_TIME_AVG_MS < HUMAN_REACTION_TIME_MAX_MS
    
    def test_default_fps(self):
        """Тест значения FPS по умолчанию."""
        assert DEFAULT_FPS == 60


class TestPrintSummary:
    """Тесты вывода сводки в консоль."""
    
    def test_print_summary_empty(self):
        """Тест вывода пустой сводки."""
        tracker = ReactionTimeTracker()
        # Не должно вызвать ошибку
        tracker.print_summary()
    
    def test_print_summary_with_data(self):
        """Тест вывода сводки с данными."""
        tracker = ReactionTimeTracker()
        
        # Добавляем данные
        tracker.on_ball_enter_separation_zone(ball_speed=10, ball_position=(100, 200))
        time.sleep(0.05)
        tracker.on_paddle_movement_start(paddle_x=200, ball_speed=10)
        tracker.on_ball_intercepted(success=True)
        
        # Не должно вызвать ошибку
        tracker.print_summary()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
