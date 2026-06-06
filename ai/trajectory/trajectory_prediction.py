"""
Module: trajectory_prediction
Основной фасад для предсказания траектории мяча.
Ответственность: оркестрация расчётов, стратегии выбора алгоритма, кэширование.

Разделён на модули:
- trajectory_cache.py - логика кэширования
- ball_simulation.py - чистая физика симуляции
- trajectory_evaluation.py - оценка и оптимизация траекторий
"""

import math
import random
from typing import List, Optional, Tuple

import pygame

from ai.game_state import GameState, Point
from ai.trajectory.trajectory_cache import TrajectoryCache
from ai.trajectory.ball_simulation import (
    simulate_ball_trajectory,
    calculate_simple_intersection,
    calculate_ultra_fast_intersection,
    BALL_RADIUS,
)
from game.game_config import PADDLE_HEIGHT
from ai.config import PaddleConfig

# Константы предсказания траектории
DEFAULT_CACHE_MAX_SIZE: int = 200
DEFAULT_GRAVITY: float = 0.5
DEFAULT_MAX_POINTS: int = 500
MAX_POINTS_FAST_BALL: int = 40
MAX_POINTS_MEDIUM_BALL: int = 60
MAX_POINTS_SLOW_BALL: int = 80
MAX_POINTS_AFTER_BOUNCE: int = 2000
MAX_RELEVANT_POINTS_DEFAULT: int = 40

# Минимальное количество точек симуляции, чтобы траектория гарантированно
# достигала уровня платформы И потолка после отскока при любой скорости мяча.
# Для speed=1 нужно ~298 шагов до платформы + ~517 до потолка = 815.
# 2000 покрывает даже speed=0.5 с запасом на стенки.
MIN_SIMULATION_POINTS: int = 2000

# Пороги скорости мяча
BALL_SPEED_FAST_THRESHOLD: float = 50.0
BALL_SPEED_MEDIUM_THRESHOLD: float = 40.0
BALL_SPEED_SLOW_THRESHOLD: float = 30.0

# Пороги расстояний для адаптивного режима
DISTANCE_VERY_CLOSE: int = 50
DISTANCE_CLOSE: int = 150
DISTANCE_MEDIUM: int = 300

# Пороги стратегии расчёта
ULTRA_FAST_BRICK_THRESHOLD: int = 15
FAST_BRICK_THRESHOLD: int = 10
ULTRA_FAST_BALL_HEIGHT: int = 250
FAST_BALL_HEIGHT: int = 300

# Константы физики отскока
BOUNCE_VELOCITY_REDUCTION: float = 1.0
BRICKS_FALLBACK_COUNT: int = 50


class TrajectoryPredictor:
    """Класс для предсказания траектории мяча"""

    def __init__(self, screen_width: int = 800, screen_height: int = 600) -> None:
        self.screen_width: int = screen_width
        self.screen_height: int = screen_height
        self.gravity: float = DEFAULT_GRAVITY
        self._cache = TrajectoryCache(max_size=DEFAULT_CACHE_MAX_SIZE)

    def predict_trajectory(
        self, game_state: GameState, max_points: int = DEFAULT_MAX_POINTS
    ) -> List[Point]:
        """Предсказывает траекторию мяча с кэшированием результатов"""
        max_points = self._adapt_max_points(game_state, max_points)

        cache_key = TrajectoryCache.create_trajectory_key(game_state, max_points)
        cached = self._cache.get_trajectory(cache_key)
        if cached is not None:
            return cached

        trajectory = simulate_ball_trajectory(
            game_state, max_points, self.screen_width, self.screen_height
        )

        self._cache.store_trajectory(cache_key, trajectory)
        return trajectory

    def predict_paddle_intersection(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """
        Предсказывает точку пересечения мяча с платформой.

        paddle_y — paddle.rect.centery (центр платформы по Y).

        Красная точка (точка падения) должна быть строго на уровне
        верхней кромки платформы + радиус мяча, НЕ двигаться по
        вертикали и НЕ находиться на стенах.

        В игре коллизия происходит когда ball.rect.bottom >= paddle.rect.top.
        В этот момент ball.rect.centery (симулируемый Y) находится на:
            paddle.rect.top - BALL_RADIUS
            = paddle_y - PADDLE_HEIGHT//2 - BALL_RADIUS

        Корректируем paddle_y для симуляции, чтобы найти X пересечения
        на правильном уровне Y.
        """
        paddle_top_y = paddle_y - PADDLE_HEIGHT // 2 - BALL_RADIUS

        ball_speed = abs(game_state.ball_velocity.y)
        bricks_count = (
            len(game_state.remaining_bricks)
            if game_state.remaining_bricks
            else BRICKS_FALLBACK_COUNT
        )
        ball_y = game_state.ball_position.y

        # Выбор стратегии расчёта в зависимости от условий
        if bricks_count <= 1:
            return self._full_trajectory_simulation(game_state, paddle_top_y)

        if (
            ball_speed >= BALL_SPEED_FAST_THRESHOLD
            and bricks_count >= ULTRA_FAST_BRICK_THRESHOLD
            and ball_y < ULTRA_FAST_BALL_HEIGHT
        ):
            return calculate_ultra_fast_intersection(
                game_state, paddle_top_y, self.screen_width
            )

        if (
            ball_speed >= BALL_SPEED_MEDIUM_THRESHOLD
            and bricks_count >= FAST_BRICK_THRESHOLD
            and ball_y < FAST_BALL_HEIGHT
        ):
            return calculate_simple_intersection(
                game_state, paddle_top_y, self.screen_width
            )

        return self._full_trajectory_simulation(game_state, paddle_top_y)

    def compute_approach_vel_x(
        self, trajectory: List[Point], landing_x: float, paddle_top_y: float
    ) -> float:
        """Вычисляет направление подлёта мяча к платформе по траектории.

        Использует последние точки траектории ДО пересечения paddle_top_y,
        чтобы определить фактическое направление мяча в момент удара
        (с учётом всех отскоков от стен/кирпичей).
        """
        landing_idx = None
        for i, pt in enumerate(trajectory):
            if pt.y >= paddle_top_y:
                landing_idx = i
                break
        if landing_idx is None or landing_idx < 2:
            return 0
        p_prev = trajectory[landing_idx - 1]
        approach_vx = landing_x - p_prev.x
        if abs(approach_vx) < 0.001:
            return 0
        return approach_vx

    def predict_paddle_center(
        self, game_state: GameState, landing_x: float,
        approach_vel_x: float = 0
    ) -> float:
        """Предсказывает позицию платформы, используя логику AI из game_loop_ai.py.

        AI не центрует платформу на точке падения — он добавляет адаптивный
        offset чтобы направить мяч на оставшиеся блоки:
          offset_px = clamp(15 + (50 - bricks) * 0.4, 15, 35)
          if vel_x >= 0: target = landing_x - offset_px  (отскок вправо)
          else:          target = landing_x + offset_px  (отскок влево)

        approach_vel_x — направление подлёта мяча к платформе (из траектории
        с учётом отскоков от стен/кирпичей). Если 0 — используется текущая
        скорость мяча (менее точный fallback).
        """
        bricks_count = (
            len(game_state.remaining_bricks)
            if game_state.remaining_bricks
            else 50
        )
        offset_px = min(35, max(15, int(15 + (50 - bricks_count) * 0.4)))
        if abs(approach_vel_x) > 0.001:
            vel_x = approach_vel_x
        else:
            vel_x = game_state.ball_velocity.x
        if vel_x >= 0:
            target = landing_x - offset_px
        else:
            target = landing_x + offset_px
        half = game_state.paddle_width // 2
        return max(half, min(self.screen_width - half, target))

    def predict_after_bounce_trajectory(
        self, game_state: GameState, bounce_point: Point, bounce_x: float,
        paddle_center_x: Optional[float] = None
    ) -> List[Point]:
        """
        Предсказывает траекторию мяча после отскока от платформы.
        paddle_center_x — опциональное смещение ракетки (для учёта движения AI
        между кадром предсказания и фактическим ударом). Если None — используется
        текущая позиция ракетки из game_state.
        ✅ ДОЛЖНО СОВПАДАТЬ С game_loop_physics_paddle.py handle_paddle_top_bounce:
           ball.vel_y = -ball.get_speed()  (всегда полная скорость вверх, НЕ -abs(vel_y))
        """
        from dataclasses import replace as _dc_replace

        if paddle_center_x is not None:
            game_state = _dc_replace(
                game_state,
                paddle_position=Point(
                    paddle_center_x, game_state.paddle_position.y
                ),
            )

        cache_key = TrajectoryCache.create_after_bounce_key(
            game_state, bounce_point, bounce_x
        )
        cached = self._cache.get_after_bounce(cache_key)
        if cached is not None:
            return cached

        new_vel_x = self._calculate_bounce_velocity_x(game_state, bounce_x)
        new_vel_y = -game_state.ball_speed

        after_bounce_state = GameState(
            ball_position=bounce_point,
            ball_velocity=Point(new_vel_x, new_vel_y),
            paddle_position=game_state.paddle_position,
            paddle_width=game_state.paddle_width,
            remaining_bricks=game_state.remaining_bricks,
            game_score=game_state.game_score,
            game_time=game_state.game_time,
            ball_speed=game_state.ball_speed,
        )

        trajectory = self.predict_trajectory(after_bounce_state, max_points=MAX_POINTS_AFTER_BOUNCE)
        self._cache.store_after_bounce(cache_key, trajectory)
        return trajectory

    def get_optimized_trajectory(
        self, game_state: GameState, max_relevant_points: int = 40
    ) -> List[Point]:
        """
        Получает оптимизированную траекторию для визуализации.

        Всегда симулирует достаточно точек, чтобы траектория достигала уровня
        платформы (500 шагов), затем обрезает до max_relevant_points.
        Результат: одинаковая длина зелёной линии при любой скорости мяча.
        """
        full_trajectory = self.predict_trajectory(
            game_state, max_points=MIN_SIMULATION_POINTS
        )
        if len(full_trajectory) <= max_relevant_points:
            return full_trajectory
        return full_trajectory[:max_relevant_points]

    def get_adaptive_trajectory(
        self, game_state: GameState, ball_y: float, paddle_y: float
    ) -> List[Point]:
        """Получает адаптивную траекторию в зависимости от расстояния до платформы"""
        distance_to_paddle = paddle_y - ball_y if ball_y < paddle_y else 0

        if distance_to_paddle < 50:
            max_points = 100
        elif distance_to_paddle < 150:
            max_points = 80
        elif distance_to_paddle < 300:
            max_points = 60
        else:
            max_points = 40

        full_trajectory = self.predict_trajectory(game_state)
        return full_trajectory[:max_points]

    def clear_cache(self) -> None:
        """Очищает все кэши"""
        self._cache.clear()

    @staticmethod
    def visualize_trajectory(
        screen: pygame.Surface,
        trajectory: List[Point],
        color: Tuple[int, int, int] = (255, 255, 0),
    ) -> None:
        """Визуализирует траекторию на экране (для отладки)"""
        if len(trajectory) < 2:
            return

    def _adapt_max_points(self, game_state: GameState, max_points: int) -> int:
        """Адаптировать количество точек в зависимости от скорости мяча"""
        ball_speed = math.sqrt(
            game_state.ball_velocity.x**2 + game_state.ball_velocity.y**2
        )

        if ball_speed >= 50:
            return min(max_points, 40)
        elif ball_speed >= 40:
            return min(max_points, 60)
        elif ball_speed >= 30:
            return min(max_points, 80)
        return max_points

    def _full_trajectory_simulation(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """
        Полная симуляция с учётом всех отскоков от блоков и стен.
        
        ✅ ИСПРАВЛЕНИЕ: теперь реально симулирует кирпичи через simulate_ball_trajectory.
        Раньше вызывал calculate_simple_intersection — линейную проекцию,
        которая ИГНОРИРУЕТ кирпичи. Ошибка: при отскоке от кирпича предсказанная
        точка падения отличалась от реальной на 85+px → платформа ехала в wrong target.
        """
        from .ball_simulation import simulate_ball_trajectory

        cache_key = TrajectoryCache.create_intersection_key(game_state, paddle_y)
        cached = self._cache.get_intersection(cache_key)
        if cached is not None:
            return cached

        # Симулируем полную траекторию с кирпичами и стенами
        trajectory = simulate_ball_trajectory(
            game_state, max_points=MIN_SIMULATION_POINTS,
            screen_width=self.screen_width,
            screen_height=self.screen_height,
        )
        if not trajectory:
            result = None
        else:
            # Находим точку пересечения с платформой.
            # paddle_y = paddle_top_y = paddle.rect.top - BALL_RADIUS
            #   = paddle.centery - PADDLE_HEIGHT//2 - BALL_RADIUS.
            # Это уровень центра мяча в момент касания верхней кромки платформы.
            # Точка пересечения (красная точка) ВСЕГДА на этом Y, не двигается
            # по вертикали и не может находиться на стенах.
            # Делаем ИНТЕРПОЛЯЦИЮ между двумя точками, между которыми мяч пересекает paddle_y.
            #
            # Траектория состоит из точек (x, y) на каждом шаге симуляции.
            # Ищем пару consecutive точек, где y переходит через paddle_y.
            best_interp = None
            for i in range(1, len(trajectory)):
                p0 = trajectory[i - 1]
                p1 = trajectory[i]
                if (p0.y <= paddle_y <= p1.y) or (p1.y <= paddle_y <= p0.y):
                    # Линейная интерполяция: t = (paddle_y - p0.y) / (p1.y - p0.y)
                    dy = p1.y - p0.y
                    if abs(dy) > 0.001:
                        t = (paddle_y - p0.y) / dy
                        interp_x = p0.x + t * (p1.x - p0.x)
                        best_interp = Point(interp_x, paddle_y)
                        break
            if best_interp is not None:
                result = best_interp
            else:
                # Fallback: ближайшая точка (если мяч не пересекает paddle_y никогда).
                # ⚠ ФИКС: Y точки принудительно равен paddle_y.
                # Без этого фикса возвращается trajectory-точка с произвольным Y,
                # и красная точка "летает" по стенам по вертикали.
                best_point = None
                best_dist = float("inf")
                best_x = None
                for pt in trajectory:
                    dist = abs(pt.y - paddle_y)
                    if dist < best_dist:
                        best_dist = dist
                        best_x = pt.x
                if best_x is not None and best_dist < PADDLE_HEIGHT * 4:
                    result = Point(best_x, paddle_y)
                else:
                    result = None

        self._cache.store_intersection(cache_key, result)
        return result

    def _calculate_bounce_velocity_x(self, game_state: GameState, bounce_x: float) -> float:
        """
        Рассчитывает горизонтальную скорость после отскока от платформы.
        ✅ ПОЛНОСТЬЮ СОВПАДАЕТ С game_loop_physics_paddle.py handle_paddle_top_bounce.
        """
        paddle_center = game_state.paddle_position.x
        relative_offset = (bounce_x - paddle_center) / (game_state.paddle_width / 2)
        relative_offset = max(-0.88, min(0.88, relative_offset))

        new_vel_x = int(relative_offset * game_state.ball_speed)

        # min_horizontal_speed — адаптивный: увеличивается при малом кол-ве блоков
        ball_speed = game_state.ball_speed
        bricks_count = len(game_state.remaining_bricks) if game_state.remaining_bricks else 50
        brick_ratio = 1 - bricks_count / 50 if bricks_count > 0 else 1
        min_horizontal_speed = max(2, int(ball_speed * (0.5 + 0.3 * brick_ratio)))
        if abs(new_vel_x) < min_horizontal_speed:
            # Идентично game: direction = 1 if offset >= 0 else -1
            should_go_right = relative_offset >= 0
            new_vel_x = min_horizontal_speed if should_go_right else -min_horizontal_speed
            new_vel_x += random.choice([-1, 0, 1])

        # clamp: max(-ball_speed, min(ball_speed, vel_x)) — идентично game
        new_vel_x = max(-ball_speed, min(ball_speed, new_vel_x))

        return new_vel_x
