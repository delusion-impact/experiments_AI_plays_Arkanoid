"""
Модуль для интеграции метрик реакции с игровым состоянием.

Содержит функции для интеграции трекера времени реакции с состоянием игры,
а также дополнительные утилиты для оценки производительности платформы.

Основные функции:
1. Интеграция с игровым циклом - обновление трекера на каждом кадре
2. Утилиты для оценки производительности
3. Константы для настройки зоны разделения
"""

from typing import Any, Optional

# Константы для совместимости с существующим кодом
SEPARATION_ZONE_TOP_DEFAULT = 200  # Значение по умолчанию
SEPARATION_ZONE_BOTTOM_DEFAULT = 400


def integrate_with_game_state(
    tracker: Any,
    ball: Any,
    paddle: Any,
    separation_zone_top: int,
    separation_zone_bottom: int,
    frame_number: int,
    paddle_moving: bool,
    target_position_set: bool,
) -> None:
    """
    Интегрирует трекер с состоянием игры.
    
    Вызывается каждый кадр для обновления состояния трекера.
    
    Args:
        tracker: Трекер времени реакции
        ball: Объект мяча
        paddle: Объект платформы
        separation_zone_top: Верхняя граница зоны разделения
        separation_zone_bottom: Нижняя граница зоны разделения
        frame_number: Номер текущего кадра
        paddle_moving: Флаг движения платформы
        target_position_set: Флаг установки целевой позиции
    """
    ball_y = ball.rect.centery
    ball_speed = ball.get_speed()
    ball_pos = (ball.rect.centerx, ball_y)
    paddle_x = paddle.rect.centerx
    
    # Проверяем вход в зону разделения
    in_separation_zone = (
        separation_zone_top <= ball_y <= separation_zone_bottom
        and ball.vel_y > 0  # Мяч движется вниз
    )
    
    if in_separation_zone:
        tracker.on_ball_enter_separation_zone(
            ball_speed=ball_speed,
            ball_position=ball_pos,
            frame_number=frame_number,
        )
        
        # Если целевая позиция установлена
        if target_position_set and hasattr(paddle, 'target_x'):
            tracker.on_target_position_set(
                target_x=paddle.target_x,
                paddle_x=paddle_x,
                ball_speed=ball_speed,
            )
        
        # Если платформа начала движение
        if paddle_moving:
            tracker.on_paddle_movement_start(
                paddle_x=paddle_x,
                ball_speed=ball_speed,
                current_frame=frame_number,
            )


def calculate_performance_score(
    reaction_time_ms: float,
    ball_speed: int,
    intercept_success: bool,
    human_avg_reaction_ms: float = 250.0,
) -> float:
    """
    Вычисляет оценку производительности для одного события.
    
    Args:
        reaction_time_ms: Время реакции в миллисекундах
        ball_speed: Скорость мяча
        intercept_success: Успешность перехвата
        human_avg_reaction_ms: Среднее время реакции человека для сравнения
        
    Returns:
        Оценка производительности от 0 до 100
    """
    score = 100.0
    
    # Штраф за медленную реакцию
    if reaction_time_ms > 0:
        speed_factor = max(1.0, ball_speed / 10.0)
        ideal_reaction = human_avg_reaction_ms / speed_factor
        
        if reaction_time_ms > ideal_reaction:
            penalty = ((reaction_time_ms - ideal_reaction) / ideal_reaction) * 30
            score -= min(penalty, 30.0)
    
    # Штраф за неудачный перехват
    if not intercept_success:
        score -= 40
    
    return max(0.0, min(100.0, score))


def get_performance_grade(score: float) -> str:
    """
    Определяет оценку производительности по числовому показателю.
    
    Args:
        score: Оценка производительности (0-100)
        
    Returns:
        Строка с оценкой
    """
    if score >= 90:
        return "Отлично"
    elif score >= 70:
        return "Хорошо"
    elif score >= 50:
        return "Удовлетворительно"
    else:
        return "Плохо"


def compare_to_human(reaction_time_ms: float) -> dict:
    """
    Сравнивает время реакции с эталонными значениями человека.
    
    Args:
        reaction_time_ms: Время реакции в миллисекундах
        
    Returns:
        Словарь с результатами сравнения
    """
    human_min = 150  # Спортсмен
    human_avg = 250  # Обычный человек
    human_max = 400  # Медленный человек
    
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
    """
    Анализатор производительности платформы.
    
    Позволяет анализировать производительность за несколько игр
    и выявлять тренды.
    """
    
    def __init__(self):
        """Инициализирует анализатор производительности."""
        self._games_scores: list = []
        self._games_reaction_times: list = []
    
    def add_game_data(
        self,
        avg_reaction_time_ms: float,
        intercept_success_rate: float,
        reaction_score: float,
    ) -> None:
        """
        Добавляет данные игры для анализа.
        
        Args:
            avg_reaction_time_ms: Среднее время реакции за игру
            intercept_success_rate: Успешность перехватов
            reaction_score: Оценка реакции
        """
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
        """
        Определяет тренд производительности.
        
        Returns:
            Строка с описанием тренда: "improving", "stable", "declining"
        """
        if len(self._games_scores) < 2:
            return "stable"
        
        # Простое сравнение последних двух игр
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
