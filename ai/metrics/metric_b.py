"""
Комплексная метрика эффективности алгоритма игры B

Реализует математическую формулу расчета эффективности ИИ
с учетом всех требуемых параметров и нормализацией 0..100
"""
import math
from dataclasses import dataclass
from typing import Optional


@dataclass
class GameStats:
    """Статистика завершенной игры для расчета метрики"""
    destroyed_bricks: int
    total_bricks: int
    avg_ball_speed: float
    total_time_sec: float
    lost_balls_count: int


@dataclass
class LevelSettings:
    """Настройки уровня для адаптации метрики"""
    min_possible_time: float
    max_ball_speed: float
    complexity: float = 0.5


class MetricBCalculator:
    """
    Калькулятор комплексной метрики эффективности B
    
    Итоговая формула:
    B = clamp(0, 100, ( Cb * Wb + Cs * Ws + Ct * Wt ) * Pl * Dl )
    """
    
    # Весовые коэффициенты
    WEIGHT_BRICKS = 0.45
    WEIGHT_SPEED = 0.20
    WEIGHT_TIME = 0.35
    
    # Коэффициент штрафа за потерю мячей
    LOSS_PENALTY_K = 0.15
    
    # Коэффициент влияния сложности уровня
    DIFFICULTY_FACTOR = 0.3

    @classmethod
    def calculate(
        cls,
        game_stats: GameStats,
        level_settings: LevelSettings
    ) -> float:
        """Рассчитать итоговую метрику B"""
        
        # Нормализация компонент
        cb = cls._normalize_bricks(game_stats)
        cs = cls._normalize_speed(game_stats, level_settings)
        ct = cls._normalize_time(game_stats, level_settings)
        
        # Взвешенная сумма базовых компонент
        base_score = (
            cb * cls.WEIGHT_BRICKS +
            cs * cls.WEIGHT_SPEED +
            ct * cls.WEIGHT_TIME
        )
        
        # Штраф за потерянные мячи
        pl = cls._calculate_loss_penalty(game_stats.lost_balls_count)
        
        # Коэффициент сложности уровня
        dl = cls._calculate_difficulty_factor(level_settings.complexity)
        
        # Итоговый расчет с ограничением диапазона
        final_score = base_score * pl * dl
        
        return max(0.0, min(100.0, final_score))
    
    @staticmethod
    def _normalize_bricks(stats: GameStats) -> float:
        """Нормализация количества сбитых блоков [0..100]"""
        if stats.total_bricks <= 0:
            return 0.0
        
        ratio = stats.destroyed_bricks / stats.total_bricks
        return ratio * 100.0
    
    @staticmethod
    def _normalize_speed(stats: GameStats, level: LevelSettings) -> float:
        """Нормализация средней скорости мяча [0..100]"""
        if level.max_ball_speed <= 0:
            return 0.0
        
        ratio = stats.avg_ball_speed / level.max_ball_speed
        return min(100.0, ratio * 100.0)
    
    @staticmethod
    def _normalize_time(stats: GameStats, level: LevelSettings) -> float:
        """Нормализация времени прохождения [0..100]"""
        if level.min_possible_time <= 0 or stats.total_time_sec <= 0:
            return 0.0
        
        time_ratio = stats.total_time_sec / level.min_possible_time
        score = 100.0 * (2.0 - time_ratio)
        
        return max(0.0, score)
    
    @classmethod
    def _calculate_loss_penalty(cls, lost_balls: int) -> float:
        """Мультипликативный экспоненциальный штраф за потерю мячей"""
        if lost_balls <= 0:
            return 1.0
        
        return math.exp(-cls.LOSS_PENALTY_K * lost_balls)
    
    @classmethod
    def _calculate_difficulty_factor(cls, complexity: float) -> float:
        """Коэффициент адаптации под сложность уровня [0.85 .. 1.15]"""
        complexity_clamped = max(0.0, min(1.0, complexity))
        return 1.0 + (complexity_clamped - 0.5) * cls.DIFFICULTY_FACTOR
    
    @classmethod
    def get_component_breakdown(
        cls,
        game_stats: GameStats,
        level_settings: LevelSettings
    ) -> dict:
        """Получить детальный разбор компонент метрики для анализа"""
        cb = cls._normalize_bricks(game_stats)
        cs = cls._normalize_speed(game_stats, level_settings)
        ct = cls._normalize_time(game_stats, level_settings)
        pl = cls._calculate_loss_penalty(game_stats.lost_balls_count)
        dl = cls._calculate_difficulty_factor(level_settings.complexity)
        
        final = cls.calculate(game_stats, level_settings)
        
        return {
            "final_score": final,
            "bricks_score": cb,
            "speed_score": cs,
            "time_score": ct,
            "loss_penalty": pl,
            "difficulty_factor": dl,
            "base_weighted_score": (
                cb * cls.WEIGHT_BRICKS +
                cs * cls.WEIGHT_SPEED +
                ct * cls.WEIGHT_TIME
            )
        }
